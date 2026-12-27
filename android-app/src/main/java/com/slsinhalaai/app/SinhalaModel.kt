package com.slsinhalaai.app

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.text.Normalizer
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.sqrt
import kotlin.random.Random

/**
 * Runs our own trained model on the phone. No Android classes, no libraries.
 * The file format is written by tools/export_model.py; the arithmetic mirrors kaggle/train.py.
 */
class SinhalaModel(bytes: ByteArray) {
    private class Linear(val weight: FloatArray, val bias: FloatArray) {
        fun apply(x: FloatArray): FloatArray {
            val n = x.size
            return FloatArray(bias.size) { row -> bias[row] + dot(weight, row * n, x, 0, n) }
        }
    }

    private class Norm(val weight: FloatArray, val bias: FloatArray) {
        fun apply(x: FloatArray): FloatArray {
            var mean = 0f
            for (v in x) mean += v
            mean /= x.size
            var variance = 0f
            for (v in x) variance += (v - mean) * (v - mean)
            val scale = 1f / sqrt(variance / x.size + 1e-5f)
            return FloatArray(x.size) { (x[it] - mean) * scale * weight[it] + bias[it] }
        }
    }

    private class Layer(val norm1: Norm, val attention: Linear, val project: Linear,
                        val norm2: Norm, val up: Linear, val down: Linear)

    private val heads: Int
    private val width: Int
    val block: Int
    val step: Int
    private val vocabulary: List<String>
    private val ids: Map<String, Int>
    private val tokens: FloatArray
    private val positions: FloatArray
    private val layers: List<Layer>
    private val norm: Norm

    init {
        val data = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        require(data.int == MAGIC) { "not a model file" }
        val count = data.int
        heads = data.int
        width = data.int
        block = data.int
        step = data.int
        val size = data.int
        require(count in 1..64 && heads > 0 && width % heads == 0 && width in 1..4096 &&
                block in 8..8192 && size in 5..100000) { "unsupported model" }
        vocabulary = List(size) {
            val token = ByteArray(data.short.toInt() and 0xffff)
            data.get(token)
            String(token, Charsets.UTF_8)
        }
        ids = vocabulary.withIndex().associate { it.value to it.index }
        fun read(n: Int) = FloatArray(n) { half(data.short.toInt()) }
        fun linear(out: Int, input: Int) = Linear(read(out * input), read(out))
        fun norm() = Norm(read(width), read(width))
        tokens = read(size * width)
        positions = read(block * width)
        layers = List(count) {
            Layer(norm(), linear(3 * width, width), linear(width, width),
                norm(), linear(4 * width, width), linear(width, 4 * width))
        }
        norm = norm()
        require(!data.hasRemaining()) { "model file has the wrong size" }
    }

    fun encode(text: String): List<Int> = graphemes(text).map { ids[it] ?: UNKNOWN }

    /** One generation: keys and values of earlier positions are kept. */
    inner class Session {
        private val keys = Array(layers.size) { FloatArray(block * width) }
        private val values = Array(layers.size) { FloatArray(block * width) }
        var length = 0
            private set

        /** Adds one token and returns the scores for the next one. */
        fun push(token: Int): FloatArray {
            require(length < block) { "text is too long" }
            var x = FloatArray(width) { tokens[token * width + it] + positions[length * width + it] }
            layers.forEachIndexed { index, layer ->
                val qkv = layer.attention.apply(layer.norm1.apply(x))
                qkv.copyInto(keys[index], length * width, width, 2 * width)
                qkv.copyInto(values[index], length * width, 2 * width, 3 * width)
                val size = width / heads
                val joined = FloatArray(width)
                val scores = FloatArray(length + 1)
                for (head in 0 until heads) {
                    val from = head * size
                    for (t in 0..length) scores[t] = dot(qkv, from, keys[index], t * width + from, size) / sqrt(size.toFloat())
                    softmax(scores)
                    for (t in 0..length) for (i in 0 until size) joined[from + i] += scores[t] * values[index][t * width + from + i]
                }
                val attended = layer.project.apply(joined)
                x = FloatArray(width) { x[it] + attended[it] }
                val hidden = layer.up.apply(layer.norm2.apply(x))
                for (i in hidden.indices) hidden[i] = gelu(hidden[i])
                val out = layer.down.apply(hidden)
                x = FloatArray(width) { x[it] + out[it] }
            }
            length++
            val last = norm.apply(x)
            return FloatArray(vocabulary.size) { dot(tokens, it * width, last, 0, width) }
        }
    }

    /**
     * Continues the prompt. temperature 0 always takes the most likely token.
     * onText receives the whole continuation so far; returning false stops.
     */
    fun generate(prompt: String, maxTokens: Int, temperature: Float, stopAtNewline: Boolean,
                 random: Random = Random.Default, onText: (String) -> Boolean = { true }): String {
        val asked = encode(prompt).takeLast(block - maxTokens.coerceAtMost(block / 2))
        require(asked.isNotEmpty()) { "empty prompt" }
        val session = Session()
        var scores = FloatArray(0)
        for (token in asked) scores = session.push(token)
        val reply = StringBuilder()
        var made = 0
        while (made < maxTokens && session.length < block) {
            val next = choose(scores, temperature, random)
            val text = vocabulary[next]
            if (stopAtNewline && text == "\n" && reply.isNotBlank()) break
            reply.append(text)
            made++
            if (!onText(reply.toString())) break
            if (session.length < block) scores = session.push(next)
        }
        return reply.toString()
    }

    private fun choose(scores: FloatArray, temperature: Float, random: Random): Int {
        for (special in 0 until SPECIALS) scores[special] = -1e30f
        if (temperature <= 0f) {
            var best = 0
            for (i in scores.indices) if (scores[i] > scores[best]) best = i
            return best
        }
        val probabilities = FloatArray(scores.size) { scores[it] / temperature }
        softmax(probabilities)
        var target = random.nextFloat()
        for (i in probabilities.indices) {
            target -= probabilities[i]
            if (target <= 0f && i >= SPECIALS) return i
        }
        return probabilities.indices.maxByOrNull { probabilities[it] } ?: UNKNOWN
    }

    companion object {
        private const val MAGIC = 0x314d4c53 // "SLM1"
        private const val SPECIALS = 4
        private const val UNKNOWN = 1

        /** Same clusters as split_graphemes in app/tokenizer.py. */
        fun graphemes(text: String): List<String> {
            val normal = Normalizer.normalize(text, Normalizer.Form.NFC)
            val clusters = mutableListOf<String>()
            val current = StringBuilder()
            var joinNext = false
            var i = 0
            while (i < normal.length) {
                val code = normal.codePointAt(i)
                i += Character.charCount(code)
                val type = Character.getType(code)
                val mark = type == Character.NON_SPACING_MARK.toInt() ||
                    type == Character.COMBINING_SPACING_MARK.toInt() || type == Character.ENCLOSING_MARK.toInt()
                val joiner = code == 0x200C || code == 0x200D
                val afterVirama = current.isNotEmpty() && current.last() == '\u0DCA'
                if (current.isNotEmpty() && !(mark || joiner || joinNext || afterVirama)) {
                    clusters.add(current.toString())
                    current.setLength(0)
                }
                current.appendCodePoint(code)
                joinNext = joiner
            }
            if (current.isNotEmpty()) clusters.add(current.toString())
            return clusters
        }

        private fun half(value: Int): Float {
            val sign = (value and 0x8000) shl 16
            val exponent = (value ushr 10) and 0x1f
            val fraction = value and 0x3ff
            return when (exponent) {
                0 -> (if (sign != 0) -1f else 1f) * fraction * (1f / 16777216f)
                31 -> Float.fromBits(sign or 0x7f800000 or (fraction shl 13))
                else -> Float.fromBits(sign or ((exponent + 112) shl 23) or (fraction shl 13))
            }
        }

        private fun dot(a: FloatArray, aFrom: Int, b: FloatArray, bFrom: Int, n: Int): Float {
            var s0 = 0f
            var s1 = 0f
            var s2 = 0f
            var s3 = 0f
            var i = 0
            while (i + 3 < n) {
                s0 += a[aFrom + i] * b[bFrom + i]
                s1 += a[aFrom + i + 1] * b[bFrom + i + 1]
                s2 += a[aFrom + i + 2] * b[bFrom + i + 2]
                s3 += a[aFrom + i + 3] * b[bFrom + i + 3]
                i += 4
            }
            while (i < n) {
                s0 += a[aFrom + i] * b[bFrom + i]
                i++
            }
            return s0 + s1 + s2 + s3
        }

        private fun softmax(x: FloatArray) {
            var high = x[0]
            for (v in x) if (v > high) high = v
            var sum = 0f
            for (i in x.indices) {
                x[i] = exp(x[i] - high)
                sum += x[i]
            }
            for (i in x.indices) x[i] /= sum
        }

        /** Exact GELU, with erf from Abramowitz and Stegun 7.1.26. */
        private fun gelu(x: Float): Float {
            val z = abs(x) * 0.70710678f
            val t = 1f / (1f + 0.3275911f * z)
            val poly = t * (0.2548296f + t * (-0.28449672f + t * (1.4214138f + t * (-1.4531521f + t * 1.0614054f))))
            val erf = 1f - poly * exp(-z * z)
            return 0.5f * x * (1f + if (x < 0f) -erf else erf)
        }
    }
}
