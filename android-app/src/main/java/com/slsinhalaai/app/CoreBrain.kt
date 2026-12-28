package com.slsinhalaai.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/**
 * First local Core Brain foundation.
 *
 * This module stores the mission contract, a persistent goal plan, task state,
 * and a deterministic next-task selector. It does not claim autonomous learning,
 * model training, web research, or external execution yet.
 */
class CoreBrain(context: Context) {
    data class BrainTask(
        val id: String,
        val title: String,
        val description: String,
        val successCriteria: String,
        val phase: String,
        val priority: Int,
        val status: String,
        val ownerApprovalRequired: Boolean
    )

    private val prefs = context.getSharedPreferences("sl_sinhala_ai", Context.MODE_PRIVATE)
    private val planKey = "core_brain_plan_v1"

    val targetNetWorthUsd: Long = 100_000L
    val firstRevenueDeadlineMonths: Int = 12
    val wealthHorizonYears: Int = 10
    val ownershipModel: String = "Human-owned legal business"

    init {
        ensurePlan()
        correctOldTarget()
    }

    /** Plans saved by earlier versions state the wrong target; task status is kept. */
    private fun correctOldTarget() {
        for (key in listOf(planKey, "local_mind_plan_v1")) {
            val saved = prefs.getString(key, null) ?: continue
            if (saved.contains("\$1M")) prefs.edit().putString(key, saved.replace("\$1M", "USD 100,000")).apply()
        }
    }

    @Synchronized
    private fun ensurePlan() {
        if (prefs.contains(planKey)) return
        val tasks = JSONArray()
            .put(taskJson("goal_contract", "Mission contract", "Define the permanent mission, constraints, and measurable outcomes.", "The USD 100,000 / 10-year wealth target and first-revenue-by-month-12 objective are stored and visible.", "FOUNDATION", 1))
            .put(taskJson("planner", "Goal decomposition engine", "Break the mission into measurable milestones and smaller tasks.", "The planner can select the next incomplete task and explain why it is next.", "FOUNDATION", 2))
            .put(taskJson("state_store", "Persistent agent state", "Track plans, task status, observations, and progress across app restarts.", "Task status and progress survive app restarts and are auditable.", "FOUNDATION", 3))
            .put(taskJson("research_tools", "Research and knowledge tools", "Add controlled ways to search, read, verify, and store useful knowledge.", "At least one research source can be used with source records and verification.", "CAPABILITIES", 4, true))
            .put(taskJson("builder_sandbox", "Builder and test sandbox", "Create a safe workspace for generating code, running tests, and reviewing changes.", "Generated changes are tested in isolation and require owner approval before release.", "CAPABILITIES", 5, true))
            .put(taskJson("business_validation", "Business opportunity validation", "Find a real customer problem and test a small legal product or service.", "A real offer is validated with customer feedback and unit economics.", "REVENUE", 6, true))
            .put(taskJson("first_revenue", "First verified revenue", "Deliver a useful product or service and record a real customer payment.", "A real payment is recorded with revenue, costs, and evidence.", "REVENUE", 7, true))
            .put(taskJson("reinvestment", "Sustainable growth and reinvestment", "Track profit, reserves, reinvestment, and business asset value.", "Monthly financial records and a defensible net-asset valuation are maintained.", "GROWTH", 8, true))
        prefs.edit().putString(planKey, tasks.toString()).apply()
    }

    private fun taskJson(
        id: String,
        title: String,
        description: String,
        success: String,
        phase: String,
        priority: Int,
        approval: Boolean = false
    ) = JSONObject()
        .put("id", id)
        .put("title", title)
        .put("description", description)
        .put("success_criteria", success)
        .put("phase", phase)
        .put("priority", priority)
        .put("status", "planned")
        .put("owner_approval_required", approval)

    @Synchronized
    fun tasks(): List<BrainTask> {
        val data = try {
            JSONArray(prefs.getString(planKey, "[]") ?: "[]")
        } catch (_: Exception) {
            JSONArray()
        }
        val result = mutableListOf<BrainTask>()
        for (i in 0 until data.length()) {
            val item = data.optJSONObject(i) ?: continue
            result.add(
                BrainTask(
                    id = item.optString("id"),
                    title = item.optString("title"),
                    description = item.optString("description"),
                    successCriteria = item.optString("success_criteria"),
                    phase = item.optString("phase"),
                    priority = item.optInt("priority"),
                    status = item.optString("status", "planned"),
                    ownerApprovalRequired = item.optBoolean("owner_approval_required")
                )
            )
        }
        return result.sortedBy { it.priority }
    }

    /** Deterministic task selection; AI-driven adaptive planning is a later milestone. */
    fun nextTask(): BrainTask? = tasks().firstOrNull { it.status == "in_progress" }
        ?: tasks().firstOrNull { it.status == "planned" }

    @Synchronized
    fun updateTaskStatus(taskId: String, newStatus: String): Boolean {
        if (newStatus !in setOf("planned", "in_progress", "completed")) return false
        val data = try {
            JSONArray(prefs.getString(planKey, "[]") ?: "[]")
        } catch (_: Exception) {
            return false
        }
        var found = false
        for (i in 0 until data.length()) {
            val item = data.optJSONObject(i) ?: continue
            if (item.optString("id") == taskId) {
                val oldStatus = item.optString("status", "planned")
                val allowed = when (newStatus) {
                    "in_progress" -> oldStatus == "planned" || oldStatus == "in_progress"
                    "completed" -> oldStatus == "in_progress" || oldStatus == "completed"
                    else -> oldStatus != "completed"
                }
                if (!allowed) return false
                item.put("status", newStatus)
                item.put("updated_at", System.currentTimeMillis())
                found = true
                break
            }
        }
        if (found) prefs.edit().putString(planKey, data.toString()).apply()
        return found
    }

    fun completedCount(): Int = tasks().count { it.status == "completed" }
    fun totalTaskCount(): Int = tasks().size
    fun progressPercent(): Int {
        val total = totalTaskCount()
        return if (total == 0) 0 else (completedCount() * 100 / total)
    }

    fun statusLabel(status: String): String = when (status) {
        "completed" -> "සම්පූර්ණයි"
        "in_progress" -> "කරමින් පවතී"
        else -> "සැලසුම් කර ඇත"
    }
}
