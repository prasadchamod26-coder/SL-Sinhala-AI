package com.slsinhalaai.app

import org.json.JSONObject
import java.io.File

/** The owner's right/wrong marks for the model's answers, kept on the phone. */
class AnswerMarks(directory: File) {
    private val file = File(directory, "answer-marks.jsonl")

    fun add(question: String, answer: String, correct: Boolean, step: Int) {
        val row = JSONObject().put("question", question).put("answer", answer)
            .put("correct", correct).put("step", step)
        file.appendText(row.toString() + "\n")
    }

    private fun rows(): List<JSONObject> =
        if (file.isFile) file.readLines().filter { it.isNotBlank() }.map { JSONObject(it) } else emptyList()

    fun summary(): String {
        val all = rows()
        return "ඔබ ලකුණු කළ උත්තර: ${all.size} (හරි ${all.count { it.optBoolean("correct") }})"
    }

    /** The latest marks as plain text, to paste into a chat. */
    fun export(): String = summary() + "\n" + rows().takeLast(20).joinToString("\n") {
        "${if (it.optBoolean("correct")) "✓" else "✗"} [${it.optInt("step")}] " +
            "${it.optString("question")} -> ${it.optString("answer")}"
    }
}
