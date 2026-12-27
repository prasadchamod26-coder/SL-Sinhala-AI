package com.slsinhalaai.app

import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/** Keeps the downloaded model. The training workflow publishes it to the "model" release. */
class ModelStore(directory: File) {
    private val file = File(directory, "sinhala-model.slm")

    fun exists() = file.isFile

    fun load() = SinhalaModel(file.readBytes())

    /** Replaces the stored model only after the new one has been read successfully. */
    fun download(onProgress: (Int) -> Unit): SinhalaModel {
        val temporary = File(file.parentFile, "model.download")
        val connection = URL(URL_OF_MODEL).openConnection() as HttpURLConnection
        try {
            connection.connectTimeout = 15000
            connection.readTimeout = 30000
            connection.setRequestProperty("User-Agent", "SL-Sinhala-AI-Android")
            if (connection.responseCode == HttpURLConnection.HTTP_NOT_FOUND) {
                throw IllegalStateException("Model එක තවම publish වෙලා නැහැ. ඊළඟ training run එකෙන් පසු උත්සාහ කරන්න.")
            }
            check(connection.responseCode == HttpURLConnection.HTTP_OK) { "Download අසාර්ථකයි (${connection.responseCode})" }
            val total = connection.contentLength
            var done = 0L
            var shown = -1
            connection.inputStream.use { input ->
                temporary.outputStream().use { output ->
                    val buffer = ByteArray(1 shl 16)
                    while (true) {
                        val n = input.read(buffer)
                        if (n < 0) break
                        output.write(buffer, 0, n)
                        done += n
                        check(done <= MAX_BYTES) { "Model file එක ඕනාවට වඩා ලොකුයි" }
                        val percent = if (total > 0) (done * 100 / total).toInt() else 0
                        if (percent != shown) {
                            shown = percent
                            onProgress(percent)
                        }
                    }
                }
            }
            val model = SinhalaModel(temporary.readBytes())
            check(temporary.renameTo(file)) { "Model එක සුරැකීමට බැරි වුණා" }
            return model
        } finally {
            connection.disconnect()
            temporary.delete()
        }
    }

    private companion object {
        const val URL_OF_MODEL =
            "https://github.com/prasadchamod26-coder/SL-Sinhala-AI/releases/download/model/sinhala-model.slm"
        const val MAX_BYTES = 100L * 1024 * 1024
    }
}
