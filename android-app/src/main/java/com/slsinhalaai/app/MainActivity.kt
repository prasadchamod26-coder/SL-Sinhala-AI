package com.slsinhalaai.app

import android.app.Activity
import android.os.Bundle
import android.graphics.Typeface
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class MainActivity : Activity() {
    private lateinit var chatBox: LinearLayout
    private lateinit var input: EditText
    private val prefs by lazy { getSharedPreferences("sl_sinhala_ai", MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 28, 24, 18)
            setBackgroundColor(0xFFF5F7FA.toInt())
        }

        val title = TextView(this).apply {
            text = "SL Sinhala AI"
            textSize = 25f
            setTypeface(null, Typeface.BOLD)
            setTextColor(0xFF14233B.toInt())
        }
        root.addView(title)

        val subtitle = TextView(this).apply {
            text = "අපේම AI පද්ධතියේ පළමු Android අනුවාදය"
            textSize = 14f
            setTextColor(0xFF526174.toInt())
            setPadding(0, 6, 0, 16)
        }
        root.addView(subtitle)

        val scroll = ScrollView(this)
        chatBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }
        scroll.addView(chatBox)
        root.addView(scroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        ))

        val composer = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        input = EditText(this).apply {
            hint = "ඔබගේ අදහස ලියන්න..."
            textSize = 16f
            setSingleLine(false)
            minLines = 1
            maxLines = 3
        }
        composer.addView(input, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))

        val send = Button(this).apply {
            text = "යවන්න"
            setOnClickListener { sendMessage() }
        }
        composer.addView(send)
        root.addView(composer)
        setContentView(root)

        restoreHistory()
    }

    private fun sendMessage() {
        val message = input.text.toString().trim()
        if (message.isEmpty()) return

        addMessage("ඔබ", message)
        saveMessage("ඔබ", message)
        input.setText("")

        val reply = "ඔබගේ අදහස ලැබුණා. මේ Seed අනුවාදයේ සැබෑ AI Model එක තවම සම්බන්ධ කර නැහැ. ඊළඟ සංවර්ධන අදියරේදී ආරක්ෂිත AI සේවා සම්බන්ධ කරනවා."
        addMessage("SL Sinhala AI", reply)
        saveMessage("SL Sinhala AI", reply)
    }

    private fun addMessage(sender: String, message: String) {
        val bubble = TextView(this).apply {
            text = "$sender\n$message"
            textSize = 15f
            setTextColor(0xFF172337.toInt())
            setPadding(16, 12, 16, 12)
            setBackgroundColor(if (sender == "ඔබ") 0xFFE1ECFF.toInt() else 0xFFFFFFFF.toInt())
        }
        val params = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        )
        params.setMargins(0, 6, 0, 6)
        chatBox.addView(bubble, params)
    }

    private fun saveMessage(sender: String, message: String) {
        val old = prefs.getString("history", "") ?: ""
        val entry = "$sender|$message"
        prefs.edit().putString("history", (old + entry + "\n").takeLast(12000)).apply()
    }

    private fun restoreHistory() {
        val history = prefs.getString("history", "") ?: ""
        if (history.isBlank()) {
            addMessage("SL Sinhala AI", "ආයුබෝවන්! මම SL Sinhala AI Seed v0.1.\nදැනට මෙය මූලික App අතුරුමුහුණතයි. සැබෑ AI මොළය ඊළඟ අදියරේදී සම්බන්ධ කරනවා.")
            return
        }
        history.lineSequence().filter { it.contains("|") }.forEach {
            val parts = it.split("|", limit = 2)
            if (parts.size == 2) addMessage(parts[0], parts[1])
        }
    }
}
