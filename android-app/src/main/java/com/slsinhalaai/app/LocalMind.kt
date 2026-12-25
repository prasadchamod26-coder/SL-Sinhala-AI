package com.slsinhalaai.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/**
 * SL Sinhala AI's first fully on-device cognitive core.
 * No hosted model, network request, or third-party inference is used here.
 * This is an early local reasoning + reviewed-memory retrieval engine,
 * NOT yet a trained generative language model.
 */
class LocalMind(context: Context) {
    data class PlannedTask(val title: String, val reason: String, val success: String)

    private val prefs = context.getSharedPreferences("sl_sinhala_ai", Context.MODE_PRIVATE)
    private val learning = LearningCore(context)
    private val brain = CoreBrain(context)
    private val planKey = "local_mind_plan_v1"

    fun think(rawQuestion: String): String {
        val question = rawQuestion.trim()
        val q = question.lowercase()
        learning.bestReviewedAnswer(question)?.let {
            return "මගේ දේශීය මතකයේ ඇති ඔබ අනුමත කළ සමාන උදාහරණයක් අනුව:\n\n$it"
        }
        if (containsAny(q, "ඊළඟ", "next task", "next step", "ඊලඟ", "දැන් මොක")) {
            val task = brain.nextTask()
            return if (task == null) "දැනට සැලසුම් කළ කාර්යයන් සියල්ල සම්පූර්ණ කර ඇත. ඊළඟ අදියර සඳහා නව ඉලක්කයක් නිර්වචනය කළ යුතුයි."
            else "මගේ වත්මන් ඉලක්ක සැලැස්ම අනුව ඊළඟ කාර්යය:\n\n${task.title}\n\nහේතුව: ${task.description}\n\nසාර්ථකත්ව පරීක්ෂාව: ${task.successCriteria}"
        }
        if (containsAny(q, "තත්ත්වය", "progress", "status", "කොච්චර", "ප්‍රගතිය")) {
            return "මගේ දේශීය Core Brain තත්ත්වය:\n\nසම්පූර්ණ කළ කාර්යයන්: ${brain.completedCount()} / ${brain.totalTaskCount()}\nප්‍රගතිය: ${brain.progressPercent()}%\nඅනුමත/නිවැරදි කළ මතක උදාහරණ: ${learning.totalRecords()}\n\nමෙය දුරකථනය තුළම ගණනය කළ තත්ත්වයකි."
        }
        if (containsAny(q, "අරමුණ", "mission", "ඉලක්කය", "goal")) {
            return "මගේ ස්ථිර මෙහෙවර:\n\nනීත්‍යානුකූල, මිනිස් හිමිකාරීත්වය යටතේ පවතින තිරසාර ව්‍යාපාරයක් ගොඩනැගීමට වැඩි හැකියාවක් ඇති AI පද්ධතියක් සංවර්ධනය කිරීම.\n\nදිගුකාලීන ඉලක්කය: වසර 10කදී USD 1,000,000 ශුද්ධ වත්කම් ඉලක්කය. පළමු සත්‍යාපිත ආදායම මාස 12ක් ඇතුළත. මේවා ඉලක්ක පමණයි; සහතිකයක් නොවේ."
        }
        if (containsAny(q, "ආයුබෝවන්", "හෙලෝ", "හායි") || Regex("\\b(hello|hi)\\b").containsMatchIn(q)) {
            return "ආයුබෝවන්! මම SL Sinhala AI හි දුරකථනය තුළ ක්‍රියාත්මක වන මුල් Local Mind එකයි. මට දැනට මගේ මෙහෙවර, කාර්ය සැලැස්ම, ප්‍රගතිය සහ ඔබ අනුමත කළ මතක උදාහරණ භාවිතා කළ හැකියි."
        }
        if (containsAny(q, "මතක", "memory", "ඉගෙන", "learning")) {
            return "මගේ දේශීය ඉගෙනුම් මතකයේ උදාහරණ ${learning.totalRecords()}ක් තිබෙනවා. ඒවා ඔබ අනුමත කළ හෝ නිවැරදි කළ සංවාදයි. ඒවා තවම ස්නායු ජාලයක model weights පුහුණු කර නැහැ; සමාන ප්‍රශ්න හඳුනාගෙන පිළිතුරු ලබාගැනීමට පමණක් භාවිතා කරනවා."
        }
        return "මේ ප්‍රශ්නයට විශ්වාසදායක පිළිතුරක් සෑදීමට අවශ්‍ය දැනුම මගේ දේශීය මොළයට තවම නැහැ.\n\nමම අනුමාන කරලා වැරදි පිළිතුරක් දෙන්නේ නැහැ. මට දැනට මෙහෙවර, ඊළඟ කාර්යය, ප්‍රගතිය සහ ඔබ අනුමත කළ මතක උදාහරණ භාවිතා කළ හැකියි. ඉදිරි අදියරේදී අපේම සිංහල භාෂා ආකෘතිය පුහුණු කිරීම සඳහා දත්ත හා පුහුණු පද්ධතිය ගොඩනගමු."
    }

    fun savedPlan(): List<PlannedTask> {
        val array = try { JSONArray(prefs.getString(planKey, "[]") ?: "[]") } catch (_: Exception) { JSONArray() }
        return (0 until array.length()).mapNotNull { i ->
            val item = array.optJSONObject(i) ?: return@mapNotNull null
            PlannedTask(item.optString("title"), item.optString("reason"), item.optString("success"))
        }
    }

    fun generateMissionPlan(callback: (Result<List<PlannedTask>>) -> Unit) {
        try {
            val tasks = brain.tasks().filter { it.status != "completed" }.take(6).map { task ->
                PlannedTask(task.title, "මෙය අපේ ${task.phase} අදියරේ ප්‍රමුඛතාව ${task.priority} කාර්යයයි. ${task.description}", task.successCriteria)
            }
            if (tasks.isEmpty()) throw IllegalStateException("සැලසුම් කළ යුතු ඉතිරි කාර්යයන් නැහැ.")
            val array = JSONArray()
            tasks.forEach { task -> array.put(JSONObject().put("title", task.title).put("reason", task.reason).put("success", task.success)) }
            prefs.edit().putString(planKey, array.toString()).apply()
            callback(Result.success(tasks))
        } catch (e: Exception) { callback(Result.failure(e)) }
    }

    private fun containsAny(text: String, vararg terms: String): Boolean = terms.any { text.contains(it) }
}
