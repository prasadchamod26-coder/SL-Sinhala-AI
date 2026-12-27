package com.slsinhalaai.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/**
 * Local, human-supervised learning dataset.
 * This stores reviewed examples; it does not update model weights.
 */
class LearningCore(context: Context) {
    private val prefs = context.getSharedPreferences("sl_sinhala_ai", Context.MODE_PRIVATE)
    private val key = "learning_records"

    @Synchronized
    fun recordFeedback(question: String, answer: String, correctedAnswer: String?, isCorrect: Boolean) {
        val records = try {
            JSONArray(prefs.getString(key, "[]") ?: "[]")
        } catch (_: Exception) {
            JSONArray()
        }
        val item = JSONObject()
            .put("created_at", System.currentTimeMillis())
            .put("question", question)
            .put("answer", answer)
            .put("is_correct", isCorrect)
            .put("status", if (isCorrect) "human_approved" else "human_corrected")
        if (!correctedAnswer.isNullOrBlank()) item.put("corrected_answer", correctedAnswer.trim())
        records.put(item)

        // Keep the newest 2,000 reviewed records on this device.
        val trimmed = JSONArray()
        val start = (records.length() - 2000).coerceAtLeast(0)
        for (i in start until records.length()) trimmed.put(records.getJSONObject(i))
        prefs.edit().putString(key, trimmed.toString()).apply()
    }

    fun totalRecords(): Int = records().length()

    fun correctedCount(): Int {
        val data = records()
        var count = 0
        for (i in 0 until data.length()) {
            if (data.optJSONObject(i)?.optString("status") == "human_corrected") count++
        }
        return count
    }

    fun approvedCount(): Int {
        val data = records()
        var count = 0
        for (i in 0 until data.length()) {
            if (data.optJSONObject(i)?.optString("status") == "human_approved") count++
        }
        return count
    }


    /**
     * Export only human-reviewed examples in JSONL chat fine-tuning format.
     * Corrected answers take precedence over the original model response.
     */
    fun exportReviewedJsonl(): String {
        val data = records()
        val lines = mutableListOf<String>()
        for (i in 0 until data.length()) {
            val item = data.optJSONObject(i) ?: continue
            val status = item.optString("status")
            if (status != "human_approved" && status != "human_corrected") continue
            val question = item.optString("question").trim()
            val answer = if (status == "human_corrected") {
                item.optString("corrected_answer").trim()
            } else {
                item.optString("answer").trim()
            }
            if (question.isEmpty() || answer.isEmpty()) continue
            val row = JSONObject()
                .put("messages", JSONArray()
                    .put(JSONObject().put("role", "system").put("content", "ඔබ SL Sinhala AI ය. පැහැදිලි, නිවැරදි සහ ස්වභාවික සිංහලෙන් පිළිතුරු දෙන්න."))
                    .put(JSONObject().put("role", "user").put("content", question))
                    .put(JSONObject().put("role", "assistant").put("content", answer)))
                .put("metadata", JSONObject()
                    .put("language", "si-LK")
                    .put("review_status", status)
                    .put("created_at", item.optLong("created_at")))
            lines.add(row.toString())
        }
        return lines.joinToString("\n")
    }


    /** Retrieve the closest human-approved/corrected answer stored on this device. */
    @Synchronized
    fun bestReviewedAnswer(question: String): String? {
        val queryTokens = tokenize(question)
        if (queryTokens.size < 2) return null
        val data = records()
        var bestScore = 0.0
        var bestAnswer: String? = null
        for (i in 0 until data.length()) {
            val item = data.optJSONObject(i) ?: continue
            val status = item.optString("status")
            if (status != "human_approved" && status != "human_corrected") continue
            val oldQuestion = tokenize(item.optString("question"))
            if (oldQuestion.isEmpty()) continue
            val overlap = queryTokens.intersect(oldQuestion.toSet()).size.toDouble()
            val score = overlap / queryTokens.size.coerceAtLeast(oldQuestion.size).toDouble()
            if (score > bestScore) {
                bestScore = score
                bestAnswer = if (status == "human_corrected") item.optString("corrected_answer")
                    else item.optString("answer")
            }
        }
        return if (bestScore >= 0.45) bestAnswer?.takeIf { it.isNotBlank() } else null
    }

    private fun tokenize(text: String): List<String> =
        text.lowercase()
            .replace(Regex("[^\\p{L}\\p{M}\\p{N}\\s\\u200C\\u200D]"), " ")
            .split(Regex("\\s+"))
            .filter { it.length > 1 }

    private fun records(): JSONArray = try {
        JSONArray(prefs.getString(key, "[]") ?: "[]")
    } catch (_: Exception) {
        JSONArray()
    }
}
