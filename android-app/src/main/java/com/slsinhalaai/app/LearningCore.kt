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

    private fun records(): JSONArray = try {
        JSONArray(prefs.getString(key, "[]") ?: "[]")
    } catch (_: Exception) {
        JSONArray()
    }
}
