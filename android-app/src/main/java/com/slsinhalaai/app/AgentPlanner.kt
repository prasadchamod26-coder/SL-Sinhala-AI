package com.slsinhalaai.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/**
 * First goal-directed planning loop.
 * The external model proposes a plan; this app stores it locally.
 * No external action is executed automatically.
 */
class AgentPlanner(context: Context) {
    private val prefs = context.getSharedPreferences("sl_sinhala_ai", Context.MODE_PRIVATE)
    private val key = "agent_generated_plan_v1"
    private val endpoint = "https://sl-sinhala-ai-api.thecriptoquest.workers.dev/chat"

    data class PlannedTask(val title: String, val reason: String, val success: String)

    fun savedPlan(): List<PlannedTask> {
        val array = try { JSONArray(prefs.getString(key, "[]") ?: "[]") } catch (_: Exception) { JSONArray() }
        return (0 until array.length()).mapNotNull { i ->
            val item = array.optJSONObject(i) ?: return@mapNotNull null
            PlannedTask(item.optString("title"), item.optString("reason"), item.optString("success"))
        }
    }

    fun generateMissionPlan(callback: (Result<List<PlannedTask>>) -> Unit) {
        Thread {
            try {
                val prompt = """
You are the planning module of SL Sinhala AI. Your permanent mission:
Build a sustainable, human-owned legal business powered by an increasingly capable AI system.
Target: USD 1,000,000 defensible net worth in 10 years. First verified revenue within 12 months.
We have only an Android seed app, a basic chat connection, local memory and a human-reviewed dataset. We do NOT yet have autonomous web research, code execution, model training, or revenue.
Create the NEXT 6 practical development tasks in correct dependency order to build a genuinely goal-directed AI agent and reach first lawful revenue. Be realistic for a zero-budget Android-phone-first project. Never claim completed capabilities. No payments, contracts, public deployments or messages without human approval.
Return ONLY valid JSON, no markdown, in this exact shape:
{"tasks":[{"title":"short task title","reason":"why this is next, in clear Sinhala","success":"measurable completion test in clear Sinhala"}]}
Use natural, correct Sinhala for reason and success. Titles may be Sinhala.
""".trimIndent()
                val connection = (URL(endpoint).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 15000
                    readTimeout = 90000
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    setRequestProperty("Accept", "application/json")
                }
                val messages = JSONArray().put(JSONObject().put("role", "user").put("content", prompt))
                connection.outputStream.use { it.write(JSONObject().put("messages", messages).toString().toByteArray(Charsets.UTF_8)) }
                val status = connection.responseCode
                val stream = if (status in 200..299) connection.inputStream else connection.errorStream
                val body = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
                connection.disconnect()
                if (status !in 200..299) throw IllegalStateException("AI service returned HTTP $status")
                val reply = JSONObject(body).optString("reply").trim()
                val start = reply.indexOf('{')
                val end = reply.lastIndexOf('}')
                if (start < 0 || end <= start) throw IllegalStateException("AI එකෙන් නිවැරදි JSON සැලැස්මක් ලැබුණේ නැහැ. නැවත උත්සාහ කරන්න.")
                val tasksJson = JSONObject(reply.substring(start, end + 1)).optJSONArray("tasks")
                    ?: throw IllegalStateException("AI සැලැස්මේ tasks ලැයිස්තුව නැහැ.")
                val parsed = mutableListOf<PlannedTask>()
                val stored = JSONArray()
                for (i in 0 until tasksJson.length()) {
                    val item = tasksJson.optJSONObject(i) ?: continue
                    val title = item.optString("title").trim()
                    if (title.isBlank()) continue
                    val reason = item.optString("reason").trim()
                    val success = item.optString("success").trim()
                    parsed.add(PlannedTask(title, reason, success))
                    stored.put(JSONObject().put("title", title).put("reason", reason).put("success", success))
                }
                if (parsed.isEmpty()) throw IllegalStateException("AI එකෙන් කාර්යයන් ලැබුණේ නැහැ.")
                prefs.edit().putString(key, stored.toString()).apply()
                callback(Result.success(parsed))
            } catch (e: Exception) {
                callback(Result.failure(e))
            }
        }.start()
    }
}
