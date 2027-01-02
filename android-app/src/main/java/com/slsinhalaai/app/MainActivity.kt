package com.slsinhalaai.app

import android.app.Activity
import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.net.Uri
import android.os.Environment
import android.provider.Settings
import android.widget.Toast
import androidx.core.content.FileProvider
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import android.os.Bundle
import android.os.Build
import android.view.WindowInsets
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

class MainActivity : Activity() {
    private data class ModuleItem(val number: String, val title: String, val description: String, val color: Int)
    private val bg = Color.rgb(8, 11, 29)
    private val panel = Color.rgb(18, 27, 52)
    private val panel2 = Color.rgb(25, 38, 70)
    private val cyan = Color.rgb(58, 220, 235)
    private val purple = Color.rgb(157, 112, 255)
    private val white = Color.rgb(239, 244, 255)
    private val muted = Color.rgb(151, 166, 194)
    private lateinit var root: LinearLayout
    private lateinit var content: LinearLayout
    private lateinit var input: EditText
    private lateinit var chatBox: LinearLayout
    private val prefs by lazy { getSharedPreferences("sl_sinhala_ai", MODE_PRIVATE) }
    private val learningCore by lazy { LearningCore(this) }
    private val coreBrain by lazy { CoreBrain(this) }
    private val localMind by lazy { LocalMind(this) }
    private val modelStore by lazy { ModelStore(filesDir) }
    private var model: SinhalaModel? = null
    private var modelBusy = false
    private var modelRequest = 0
    private data class Answer(val question: String, val answer: String, val step: Int)
    private var lastAnswer: Answer? = null
    private val marks by lazy { AnswerMarks(filesDir) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = bg
        window.navigationBarColor = bg
        window.decorView.systemUiVisibility = 0
        showPage("Dashboard")
        checkForAppUpdate()
        checkForAiRequests()
    }


    /** Shows the AI's open requests; the owner decides whether to merge. */
    private fun checkForAiRequests() {
        val repo = "prasadchamod26-coder/SL-Sinhala-AI"
        Thread {
            var connection: HttpURLConnection? = null
            try {
                connection = (URL("https://api.github.com/repos/$repo/pulls?state=open&per_page=50").openConnection() as HttpURLConnection).apply {
                    connectTimeout = 12000
                    readTimeout = 12000
                    setRequestProperty("Accept", "application/vnd.github+json")
                    setRequestProperty("User-Agent", "SL-Sinhala-AI-Android")
                }
                if (connection.responseCode != HttpURLConnection.HTTP_OK) return@Thread
                val pulls = org.json.JSONArray(connection.inputStream.bufferedReader().use { it.readText() })
                // Only requests made by this repository's own workflow; anyone can open a PR on a public repo.
                val requests = (0 until pulls.length()).map { pulls.getJSONObject(it) }.filter {
                    it.optJSONObject("user")?.optString("login") == "github-actions[bot]" &&
                        it.optJSONObject("head")?.optJSONObject("repo")?.optString("full_name") == repo
                }
                val newest = requests.firstOrNull() ?: return@Thread
                val number = newest.optInt("number")
                val sha = newest.getJSONObject("head").getString("sha")
                val url = "https://github.com/$repo/pull/$number"
                runOnUiThread {
                    if (isFinishing || isDestroyed) return@runOnUiThread
                    AlertDialog.Builder(this)
                        .setTitle("AI එකෙන් request එකක් (${requests.size})")
                        .setMessage("${newest.optString("title")}\n\nවෙනස බලලා, කැමති නම් Merge කරන්න.")
                        .setNegativeButton("පසුව", null)
                        .setNeutralButton("බලන්න") { _, _ -> startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
                        .setPositiveButton("Merge") { _, _ -> approveRequest(repo, number, sha) }
                        .show()
                }
            } catch (_: Exception) {
                // Offline or rate limited: try again the next time the app opens.
            } finally {
                connection?.disconnect()
            }
        }.start()
    }

    private fun approveRequest(repo: String, number: Int, sha: String) {
        val store = TokenStore(this)
        val saved = store.load()
        if (saved != null) {
            mergeRequest(repo, number, sha, saved)
            return
        }
        val field = EditText(this).apply {
            hint = "github_pat_..."
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        AlertDialog.Builder(this)
            .setTitle("GitHub token එක දාන්න")
            .setMessage("මේ repo එකට විතරක් හදපු fine-grained token එකක් දාන්න. එය මේ phone එකේ encrypt කර තබයි.")
            .setView(field)
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Save & Merge") { _, _ ->
                val token = field.text.toString().trim()
                if (token.startsWith("github_pat_")) {
                    store.save(token)
                    mergeRequest(repo, number, sha, token)
                } else {
                    Toast.makeText(this, "Fine-grained token එකක් (github_pat_) අවශ්‍යයි.", Toast.LENGTH_LONG).show()
                }
            }
            .show()
    }

    /** Merges exactly the commit that was shown; GitHub refuses if the request changed since. */
    private fun mergeRequest(repo: String, number: Int, sha: String, token: String) {
        Thread {
            var connection: HttpURLConnection? = null
            val message = try {
                connection = (URL("https://api.github.com/repos/$repo/pulls/$number/merge").openConnection() as HttpURLConnection).apply {
                    requestMethod = "PUT"
                    doOutput = true
                    connectTimeout = 12000
                    readTimeout = 20000
                    setRequestProperty("Accept", "application/vnd.github+json")
                    setRequestProperty("Authorization", "Bearer $token")
                    setRequestProperty("User-Agent", "SL-Sinhala-AI-Android")
                }
                val body = JSONObject().put("sha", sha).put("merge_method", "squash").toString()
                connection.outputStream.use { it.write(body.toByteArray()) }
                when (val code = connection.responseCode) {
                    200 -> "Merge කළා."
                    401 -> {
                        TokenStore(this).clear()
                        "Token එක වැරදියි හෝ කල් ඉකුත් වෙලා. නැවත දාන්න."
                    }
                    403, 404 -> {
                        TokenStore(this).clear()
                        "Token එකට අවසර නැහැ. Permissions බලා නැවත දාන්න."
                    }
                    else -> "Merge කරන්න බැරි වුණා (error $code)."
                }
            } catch (_: Exception) {
                "Internet සම්බන්ධතාවය පරීක්ෂා කරන්න."
            } finally {
                connection?.disconnect()
            }
            runOnUiThread { Toast.makeText(this, message, Toast.LENGTH_LONG).show() }
        }.start()
    }

    private fun checkForAppUpdate(showNoUpdate: Boolean = false) {
        Thread {
            var connection: HttpURLConnection? = null
            try {
                connection = (URL("https://api.github.com/repos/prasadchamod26-coder/SL-Sinhala-AI/releases/latest").openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 12000
                    readTimeout = 12000
                    setRequestProperty("Accept", "application/vnd.github+json")
                    setRequestProperty("User-Agent", "SL-Sinhala-AI-Android")
                }
                if (connection.responseCode != HttpURLConnection.HTTP_OK) throw Exception("Release check failed")
                val release = JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
                val tag = release.optString("tag_name")
                val assets = release.optJSONArray("assets") ?: return@Thread
                var apkUrl: String? = null
                for (i in 0 until assets.length()) {
                    val asset = assets.getJSONObject(i)
                    if (asset.optString("name") == "android-app-release.apk") {
                        apkUrl = asset.optString("browser_download_url")
                        break
                    }
                }
                val latestCode = tag.removePrefix("v").split(".").fold(0L) { acc, part ->
                    acc * 1000L + (part.toLongOrNull() ?: 0L)
                }
                val currentCode = if (Build.VERSION.SDK_INT >= 28) {
                    packageManager.getPackageInfo(packageName, 0).longVersionCode
                } else {
                    @Suppress("DEPRECATION")
                    packageManager.getPackageInfo(packageName, 0).versionCode.toLong()
                }
                runOnUiThread {
                    if (apkUrl != null && latestCode > currentCode) {
                        AlertDialog.Builder(this)
                            .setTitle("Update available / අලුත් Update එකක්")
                            .setMessage("SL Sinhala AI $tag ලබාගත හැකියි. දැන් Download කර Install කරන්නද?")
                            .setNegativeButton("පසුව") { d, _ -> d.dismiss() }
                            .setPositiveButton("Download & Install") { _, _ -> downloadAndInstallUpdate(apkUrl) }
                            .show()
                    } else if (showNoUpdate) {
                        Toast.makeText(this, "ඔබ භාවිතා කරන්නේ අලුත්ම Version එකයි.", Toast.LENGTH_LONG).show()
                    }
                }
            } catch (_: Exception) {
                if (showNoUpdate) runOnUiThread {
                    Toast.makeText(this, "Update පරීක්ෂා කිරීමට Internet සම්බන්ධතාවය පරීක්ෂා කරන්න.", Toast.LENGTH_LONG).show()
                }
            } finally {
                connection?.disconnect()
            }
        }.start()
    }

    private fun downloadAndInstallUpdate(apkUrl: String) {
        Toast.makeText(this, "Update එක Download වෙමින් පවතී...", Toast.LENGTH_LONG).show()
        Thread {
            var connection: HttpURLConnection? = null
            try {
                connection = (URL(apkUrl).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 15000
                    readTimeout = 30000
                    instanceFollowRedirects = true
                    setRequestProperty("User-Agent", "SL-Sinhala-AI-Android")
                }
                if (connection.responseCode != HttpURLConnection.HTTP_OK) throw Exception("Download failed")
                val apkFile = File(cacheDir, "sl-sinhala-ai-update.apk")
                connection.inputStream.use { input ->
                    FileOutputStream(apkFile).use { output -> input.copyTo(output) }
                }
                if (!apkFile.exists() || apkFile.length() < 100000L) throw Exception("Downloaded APK is invalid")
                runOnUiThread {
                    Toast.makeText(this, "Download සම්පූර්ණයි.", Toast.LENGTH_SHORT).show()
                    installDownloadedUpdate(apkFile)
                }
            } catch (_: Exception) {
                runOnUiThread { Toast.makeText(this, "Update Download අසාර්ථකයි. පසුව නැවත උත්සාහ කරන්න.", Toast.LENGTH_LONG).show() }
            } finally {
                connection?.disconnect()
            }
        }.start()
    }

    private fun installDownloadedUpdate(apkFile: File) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {
            AlertDialog.Builder(this)
                .setTitle("Install permission required")
                .setMessage("SL Sinhala AI Update එක Install කිරීමට මෙම App එකට අවසර දෙන්න. Settings වෙත ගොස් 'Allow from this source' සක්‍රිය කරන්න. ඉන්පසු App එක නැවත විවෘත කරන්න.")
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Open Settings") { _, _ ->
                    prefs.edit().putBoolean("pending_update_install", true).apply()
                    startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
                }
                .show()
            return
        }
        try {
            val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", apkFile)
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            startActivity(intent)
        } catch (_: Exception) {
            Toast.makeText(this, "APK Installer විවෘත කළ නොහැක.", Toast.LENGTH_LONG).show()
        }
    }

    override fun onResume() {
        super.onResume()
        val pendingApk = File(cacheDir, "sl-sinhala-ai-update.apk")
        val waitingForPermission = prefs.getBoolean("pending_update_install", false)
        if (waitingForPermission && pendingApk.exists() && pendingApk.length() > 100000L &&
            (Build.VERSION.SDK_INT < Build.VERSION_CODES.O || packageManager.canRequestPackageInstalls())) {
            prefs.edit().putBoolean("pending_update_install", false).apply()
            installDownloadedUpdate(pendingApk)
        }
    }

    private fun showPage(page: String) {
        root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(Color.rgb(8, 12, 32), Color.rgb(17, 20, 48), Color.rgb(12, 28, 47)))
            setPadding(dp(18), dp(14), dp(18), dp(8))
            // Keep the bottom navigation above Android's system navigation bar.
            setOnApplyWindowInsetsListener { view, insets ->
                val topInset: Int
                val bottomInset: Int
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                    val bars = insets.getInsets(WindowInsets.Type.systemBars())
                    topInset = bars.top
                    bottomInset = bars.bottom
                } else {
                    @Suppress("DEPRECATION")
                    topInset = insets.systemWindowInsetTop
                    @Suppress("DEPRECATION")
                    bottomInset = insets.systemWindowInsetBottom
                }
                view.setPadding(dp(18), dp(14) + topInset, dp(18), dp(8) + bottomInset)
                insets
            }
        }
        root.addView(header())
        content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val pageScroll = ScrollView(this).apply {
            isFillViewport = false
            addView(content, android.widget.FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ))
        }
        root.addView(pageScroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        ))
        root.addView(navigation(page))
        setContentView(root)

        when (page) {
            "Chat" -> buildChat()
            "Model" -> buildModelPage()
            "Core" -> buildCoreBrainPage()
            "Research" -> buildInfoPage(
                "RESEARCH LAB", "පර්යේෂණ හා දැනුම",
                "අලුත් දැනුම, තාක්ෂණය සහ අවස්ථා සොයා බැලීම සඳහා වෙන් කළ ඉඩ.",
                listOf("Knowledge Library" to "දැනුම් ගබඩාව — ඉදිරි අදියරේදී", "Opportunity Scanner" to "අවස්ථා විශ්ලේෂණය — ඉදිරි අදියරේදී", "Learning Notes" to "අධ්‍යයන සටහන් — ඉදිරි අදියරේදී")
            )
            "Skills" -> buildInfoPage(
                "CAPABILITY MATRIX", "හැකියාවන් හා මෙවලම්",
                "AI එකට එක් කිරීමට සැලසුම් කරන කුසලතා. මේවා තවම සක්‍රිය සේවා නොවේ.",
                listOf("Content Studio" to "ලිවීම සහ අන්තර්ගත නිර්මාණය", "Web & App Builder" to "වෙබ් සහ Android සංවර්ධනය", "Data Analysis" to "දත්ත විශ්ලේෂණය")
            )
            "Memory" -> buildInfoPage(
                "MEMORY CORE", "මතක පද්ධතිය",
                "දැනට App එකේ Chat History දුරකථනයේම සුරැකේ. දිගුකාලීන AI Memory එක පසුව සම්බන්ධ කරමු.",
                listOf("Local Chat History" to "දුරකථනයේ සුරැකෙන සංවාද", "Knowledge Memory" to "දැනුම් මතකය — ඉදිරි අදියරේදී", "Privacy" to "දත්ත පාලනය සහ රහස්‍යභාවය")
            )
            "Revenue" -> buildInfoPage(
                "REVENUE ENGINE", "ආදායම් මධ්‍යස්ථානය",
                "නීත්‍යානුකූල සේවා සහ නිෂ්පාදන හරහා ආදායම් අවස්ථා සැලසුම් කිරීම.",
                listOf("Opportunity Board" to "ආදායම් අවස්ථා — ඉදිරි අදියරේදී", "Income Tracker" to "ආදායම් වාර්තා — ඉදිරි අදියරේදී", "Reinvestment Plan" to "සංවර්ධනයට නැවත ආයෝජනය")
            )
            "Security" -> buildInfoPage(
                "SAFETY & CONTROL", "ආරක්ෂාව සහ පාලනය",
                "වැදගත් බාහිර ක්‍රියා සඳහා මිනිස් අනුමැතිය අවශ්‍ය විය යුතුයි.",
                listOf("Policy Guard" to "නීති හා ආරක්ෂක සීමා", "Approval Gate" to "ගෙවීම් සහ ප්‍රකාශන සඳහා අනුමැතිය", "Activity Log" to "ක්‍රියාකාරකම් වාර්තා — ඉදිරි අදියරේදී")
            )
            "Evolution" -> buildEvolutionPage()
            else -> buildDashboard()
        }
    }

    private fun header(): View {
        val box = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(4), 0, dp(16))
        }
        val mark = TextView(this).apply {
            text = "AI"
            textSize = 17f
            setTypeface(null, Typeface.BOLD)
            setTextColor(bg)
            gravity = Gravity.CENTER
            background = GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(cyan, purple)).apply { cornerRadius = dp(14).toFloat() }
        }
        box.addView(mark, LinearLayout.LayoutParams(dp(46), dp(46)))
        val labels = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), 0, 0, 0)
        }
        labels.addView(label("SL SINHALA AI", 17f, white, true))
        labels.addView(label("INTELLIGENCE SYSTEM  •  v${packageManager.getPackageInfo(packageName, 0).versionName}", 9f, muted, true))
        box.addView(labels, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val status = TextView(this).apply {
            text = "● SEED"
            textSize = 10f
            setTextColor(cyan)
            setPadding(dp(10), dp(7), dp(10), dp(7))
            background = shape(panel2, 20)
            setOnClickListener { checkForAppUpdate(showNoUpdate = true) }
        }
        box.addView(status)
        return box
    }

    private fun buildDashboard() {
        content.addView(label("YOUR AI COMMAND CENTER", 10f, cyan, true))
        content.addView(label("ආයුබෝවන්! Welcome back.", 23f, white, true), margin(0, 5, 0, 4))
        content.addView(label("ඔබේ AI පද්ධතියේ වර්තමාන තත්ත්වය", 13f, muted, false), margin(0, 0, 0, 16))

        val hero = card()
        hero.addView(label("SYSTEM STATUS  /  SEED v0.1", 10f, cyan, true))
        hero.addView(label("Foundation is ready.", 21f, white, true), margin(0, 9, 0, 4))
        hero.addView(label("Local rule-based chat • Local Learning Core initialized", 12f, muted, false))
        val progress = View(this).apply {
            background = shape(GradientDrawable.Orientation.LEFT_RIGHT, intArrayOf(cyan, purple), 8)
        }
        hero.addView(progress, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(5)).apply { topMargin = dp(16) })
        hero.addView(label("NEXT MILESTONE  ·  Build and validate our own Sinhala model", 10f, muted, true), margin(0, 10, 0, 0))
        content.addView(hero, margin(0, 0, 0, 14))

        content.addView(trainingCard(), margin(0, 0, 0, 14))

        content.addView(label("SYSTEM MODULES", 11f, muted, true), margin(0, 0, 0, 9))
        val modules = listOf(
            ModuleItem("01", "AI CHAT", "Local rule-based replies", cyan),
            ModuleItem("02", "RESEARCH", "Planned module", purple),
            ModuleItem("03", "SKILLS", "Planned module", cyan),
            ModuleItem("04", "MEMORY", "Local chat history active", purple),
            ModuleItem("05", "REVENUE", "Planned module", cyan),
            ModuleItem("06", "LEARNING", "${learningCore.totalRecords()} reviewed records", purple)
        )
        val grid = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        for (i in modules.indices step 2) {
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            row.addView(moduleCard(modules[i]), LinearLayout.LayoutParams(0, dp(104), 1f).apply { rightMargin = dp(6); bottomMargin = dp(8) })
            row.addView(moduleCard(modules[i + 1]), LinearLayout.LayoutParams(0, dp(104), 1f).apply { leftMargin = dp(6); bottomMargin = dp(8) })
            grid.addView(row)
        }
        content.addView(grid)
        val note = card()
        note.addView(label("HONEST STATUS", 10f, purple, true))
        note.addView(label("Chat එක දුරකථනයේම ඇති නීති අනුව උත්තර දෙයි; පුහුණු වන අපේ model එක My Model පිටුවේ වෙනම අත්හදා බලන්න පුළුවන්. Learning Core එක මිනිස් ප්‍රතිචාර සහ නිවැරදි කිරීම් දුරකථනයේ සුරකියි. Model එක පුහුණු වන්නේ Kaggle හි ය.", 12f, muted, false), margin(0, 7, 0, 0))
        content.addView(note, margin(0, 4, 0, 0))
    }

    /** Public, read-only training status written to the repository's "status" branch. */
    private fun trainingCard(): View {
        val c = card()
        c.addView(label("MODEL TRAINING", 10f, cyan, true))
        val text = label("Loading...", 12f, white, false)
        c.addView(text, margin(0, 7, 0, 0))
        Thread {
            var connection: HttpURLConnection? = null
            val message = try {
                connection = (URL("https://raw.githubusercontent.com/prasadchamod26-coder/SL-Sinhala-AI/status/status.json").openConnection() as HttpURLConnection).apply {
                    connectTimeout = 12000
                    readTimeout = 12000
                }
                if (connection.responseCode == HttpURLConnection.HTTP_OK) {
                    val status = JSONObject(connection.inputStream.bufferedReader().use { it.readText() })
                    val exam = status.optJSONObject("exam")
                    "Steps: ${status.optInt("step")}\nValidation loss: ${"%.3f".format(status.optDouble("validation_loss"))}\n" +
                        "විභාග ලකුණු: ${exam?.let { "${it.optDouble("marks_percent")}%" } ?: "තවම නැහැ"}\n" +
                        "Updated: ${status.optString("updated")}"
                } else {
                    "තවම ප්‍රතිඵල නැහැ. ඊළඟ training run එකෙන් පසු පෙනේවි."
                }
            } catch (_: Exception) {
                "Internet සම්බන්ධතාවය පරීක්ෂා කරන්න."
            } finally {
                connection?.disconnect()
            }
            runOnUiThread { text.text = message }
        }.start()
        return c
    }

    private fun moduleCard(item: ModuleItem): View {
        val c = card()
        c.addView(label(item.number, 10f, item.color, true))
        c.addView(label(item.title, 14f, white, true), margin(0, 6, 0, 3))
        c.addView(label(item.description, 10f, muted, false))
        return c
    }

    private fun buildCoreBrainPage() {
        content.addView(label("LOCAL AUTONOMOUS FOUNDATION  /  v${packageManager.getPackageInfo(packageName, 0).versionName}", 10f, cyan, true))
        content.addView(label("Core Brain", 23f, white, true), margin(0, 5, 0, 5))
        content.addView(label("ප්‍රධාන ඉලක්කය තේරුම්ගෙන, කාර්යයන් සැලසුම් කර, ප්‍රගතිය සුරකින මූලික පද්ධතිය.", 13f, muted, false), margin(0, 0, 0, 14))

        val mission = card()
        mission.addView(label("PERMANENT MISSION", 10f, cyan, true))
        mission.addView(label("Build a sustainable, human-owned business powered by an increasingly capable AI system.", 15f, white, true), margin(0, 7, 0, 7))
        mission.addView(label("10-year net-worth target: \$100,000 USD", 14f, cyan, true))
        mission.addView(label("First verified revenue target: within 12 months", 12f, muted, false), margin(0, 4, 0, 0))
        mission.addView(label("Ownership: Human-owned legal business", 12f, muted, false), margin(0, 4, 0, 0))
        content.addView(mission, margin(0, 0, 0, 12))

        val progress = card()
        progress.addView(label("PLAN PROGRESS", 10f, purple, true))
        progress.addView(label("${coreBrain.completedCount()} / ${coreBrain.totalTaskCount()} tasks completed  •  ${coreBrain.progressPercent()}%", 17f, white, true), margin(0, 6, 0, 4))
        progress.addView(label("මෙය සැලසුම් කාර්යයන්හි හිමිකරු විසින් තහවුරු කළ තත්ත්වයයි; AI හැකියාවන් හෝ ආදායම පිළිබඳ මිනුමක් නොවේ.", 11f, muted, false))
        content.addView(progress, margin(0, 0, 0, 12))

        val next = coreBrain.nextTask()
        val nextCard = card()
        nextCard.addView(label("NEXT PLANNED ACTION", 10f, cyan, true))
        if (next != null) {
            nextCard.addView(label(next.title, 16f, white, true), margin(0, 6, 0, 4))
            nextCard.addView(label(next.description, 12f, muted, false))
        } else {
            nextCard.addView(label("සියලු සැලසුම් කාර්යයන් සම්පූර්ණ ලෙස සලකුණු කර ඇත.", 13f, white, true), margin(0, 6, 0, 0))
        }
        content.addView(nextCard, margin(0, 0, 0, 12))

        val plannerCard = card()
        plannerCard.addView(label("NEXT TASKS", 10f, cyan, true))
        plannerCard.addView(label("ඉවර නොවූ කාර්යයන් ප්‍රමුඛතා පිළිවෙළට පෙන්වයි. මෙය කලින් ලියා ඇති ලැයිස්තුවකි; AI model එකක් හිතා හදන්නක් නොවේ.", 12f, muted, false), margin(0, 6, 0, 8))
        val generatePlanButton = Button(this).apply {
            text = "Run local planning cycle"
            isAllCaps = false
            setTextColor(Color.WHITE)
            setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.rgb(38, 104, 128)))
            setOnClickListener { generateAgentPlan() }
        }
        plannerCard.addView(generatePlanButton)
        localMind.savedPlan().forEachIndexed { index, task ->
            plannerCard.addView(label("${index + 1}. ${task.title}", 14f, white, true), margin(0, 9, 0, 2))
            plannerCard.addView(label("ඊළඟට මෙය ඇයි: ${task.reason}", 11f, muted, false))
            plannerCard.addView(label("සාර්ථකත්ව පරීක්ෂාව: ${task.success}", 11f, cyan, false), margin(0, 3, 0, 0))
        }
        content.addView(plannerCard, margin(0, 0, 0, 12))

        content.addView(label("MISSION TASKS", 10f, muted, true), margin(0, 0, 0, 8))
        coreBrain.tasks().forEach { task ->
            val c = card()
            c.addView(label("${task.phase}  /  PRIORITY ${task.priority}", 9f, purple, true))
            c.addView(label(task.title, 15f, white, true), margin(0, 5, 0, 4))
            c.addView(label(task.description, 12f, muted, false))
            c.addView(label("සාර්ථකත්ව නිර්ණායකය: ${task.successCriteria}", 11f, muted, false), margin(0, 6, 0, 4))
            val statusColor = when (task.status) {
                "completed" -> cyan
                "in_progress" -> Color.rgb(255, 197, 91)
                else -> muted
            }
            c.addView(label("තත්ත්වය: ${coreBrain.statusLabel(task.status)}", 11f, statusColor, true), margin(0, 2, 0, 6))
            if (task.ownerApprovalRequired) {
                c.addView(label("බාහිර ක්‍රියාත්මක කිරීමකට පෙර හිමිකරුගේ අනුමැතිය අවශ්‍යයි.", 10f, purple, false), margin(0, 0, 0, 6))
            }
            if (task.status != "completed") {
                val actionButton = Button(this).apply {
                    text = if (task.status == "in_progress") "Mark complete (owner confirmed)" else "Start task"
                    isAllCaps = false
                    setTextColor(Color.WHITE)
                    setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.rgb(38, 104, 128)))
                    setOnClickListener {
                        val newStatus = if (task.status == "in_progress") "completed" else "in_progress"
                        if (coreBrain.updateTaskStatus(task.id, newStatus)) showPage("Core")
                    }
                }
                c.addView(actionButton)
            }
            content.addView(c, margin(0, 0, 0, 8))
        }

        val boundary = card()
        boundary.addView(label("HONEST CAPABILITY BOUNDARY", 10f, purple, true))
        boundary.addView(label("මෙම අදියරේ Local Mind එක දුරකථනය තුළම ක්‍රියාත්මක වන නීති-පදනම් තර්කනය සහ මිනිසා අනුමත කළ මතක උදාහරණ සෙවීම භාවිතා කරයි. අපේම පුහුණු කරන model එක \"My Model\" පිටුවේ ඇත; එය තවම පර්යේෂණ මට්ටමේ වන අතර කරුණු බොහෝ විට වැරදියි. මේ පිටුව එය භාවිතා නොකරයි. බාහිර AI සේවාවක් භාවිතා නොකරයි.", 12f, muted, false), margin(0, 7, 0, 0))
        content.addView(boundary, margin(0, 4, 0, 12))
    }

    private fun generateAgentPlan() {
        Toast.makeText(this, "ලැයිස්තුව සකස් කරයි...", Toast.LENGTH_LONG).show()
        localMind.generateMissionPlan { result ->
            runOnUiThread {
                result.onSuccess {
                    Toast.makeText(this, "ලැයිස්තුව දුරකථනයේ සුරැකුවා.", Toast.LENGTH_LONG).show()
                    showPage("Core")
                }.onFailure { error ->
                    AlertDialog.Builder(this)
                        .setTitle("ලැයිස්තුව සකස් කළ නොහැක")
                        .setMessage(error.message ?: "නැවත උත්සාහ කරන්න.")
                        .setPositiveButton("හරි", null)
                        .show()
                }
            }
        }
    }

    private fun buildEvolutionPage() {
        content.addView(label("SELF-DEVELOPMENT MONITOR", 10f, cyan, true))
        content.addView(label("Evolution History", 23f, white, true), margin(0, 5, 0, 5))
        content.addView(label("AI පද්ධතියේ දියුණුව, ඉගෙනීම් සහ වෙනස්කම් පිළිබඳ සත්‍ය වාර්තා.", 13f, muted, false), margin(0, 0, 0, 14))

        val status = card()
        status.addView(label("CURRENT STATE  /  SEED v0.1", 10f, cyan, true))
        status.addView(label("Human-supervised Learning Core is active.", 16f, white, true), margin(0, 7, 0, 4))
        status.addView(label("මිනිස් ප්‍රතිචාර සහ නිවැරදි කිරීම් දුරකථනයේ පුහුණු දත්ත ලෙස සුරැකේ. මෙය තවම Model weights වෙනස් කිරීමක් නොවේ; ස්වයංක්‍රීය code වෙනස් කිරීමක්ද සිදු නොවේ.", 12f, muted, false))
        content.addView(status, margin(0, 0, 0, 12))

        content.addView(label("VERIFIED DEVELOPMENT METRICS", 10f, muted, true), margin(0, 0, 0, 8))
        val metrics = listOf(
            learningCore.totalRecords().toString().padStart(2, '0') to "Human feedback records",
            learningCore.correctedCount().toString().padStart(2, '0') to "Corrected examples",
            learningCore.approvedCount().toString().padStart(2, '0') to "Approved examples",
            "00" to "Model training runs"
        )
        metrics.chunked(2).forEach { pair ->
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            pair.forEach { metric ->
                val c = card()
                c.addView(label(metric.first, 22f, cyan, true))
                c.addView(label(metric.second, 11f, muted, true), margin(0, 4, 0, 0))
                row.addView(c, LinearLayout.LayoutParams(0, dp(82), 1f).apply {
                    if (metric == pair.first()) rightMargin = dp(5) else leftMargin = dp(5)
                    bottomMargin = dp(8)
                })
            }
            content.addView(row)
        }

        val exportCard = card()
        exportCard.addView(label("TRAINING DATASET", 10f, cyan, true))
        exportCard.addView(label("අනුමත කළ සහ නිවැරදි කළ උදාහරණ JSONL ගොනුවක් ලෙස Export කරන්න. Model training සඳහා පසුව භාවිතා කළ හැකියි.", 12f, muted, false), margin(0, 6, 0, 8))
        val exportButton = Button(this).apply {
            text = "Export reviewed dataset"
            isAllCaps = false
            setTextColor(Color.WHITE)
            setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.rgb(38, 104, 128)))
            setOnClickListener { exportLearningDataset() }
        }
        exportCard.addView(exportButton)
        content.addView(exportCard, margin(0, 0, 0, 12))
        content.addView(label("DEVELOPMENT TIMELINE", 10f, muted, true), margin(0, 5, 0, 8))
        val events = listOf(
            "Foundation Android app created" to "Completed · Initial seed",
            "Bilingual tech dashboard" to "Completed · UI milestone",
            "Chat history storage" to "Available · Local device storage",
            "Local Mind reasoning core" to "Available · On-device prototype",
            "Local Learning Core" to "Available · Human-reviewed dataset storage",
            "Own Sinhala language model training" to "Pending · Training data, tokenizer, model and evaluation"
        )
        events.forEachIndexed { index, event ->
            val c = card()
            c.addView(label("%02d  /  %s".format(index + 1, event.first), 13f, white, true))
            c.addView(label(event.second, 11f, if (event.second.startsWith("Completed") || event.second.startsWith("Available")) cyan else muted, false), margin(0, 4, 0, 0))
            content.addView(c, margin(0, 0, 0, 7))
        }
        val note = card()
        note.addView(label("HOW THIS WILL WORK", 10f, purple, true))
        note.addView(label("AI එකක් යෝජනාවක් ඉදිරිපත් කළ විට, එය පරීක්ෂා කළ විට සහ අනුමැතියෙන් ක්‍රියාත්මක කළ විට වෙන වෙනම දිනය සහිත වාර්තා මෙහි සටහන් කරමු. සත්‍ය සිදුවීම් පමණක් ගණන් කරමු.", 12f, muted, false), margin(0, 7, 0, 0))
        content.addView(note, margin(0, 4, 0, 0))
    }

    private fun exportLearningDataset() {
        val jsonl = learningCore.exportReviewedJsonl()
        if (jsonl.isBlank()) {
            Toast.makeText(this, "Export කිරීමට තවම අනුමත පුහුණු උදාහරණ නැහැ.", Toast.LENGTH_LONG).show()
            return
        }
        try {
            val file = File(cacheDir, "sl-sinhala-ai-reviewed-dataset.jsonl")
            FileOutputStream(file).use { it.write(jsonl.toByteArray(Charsets.UTF_8)) }
            val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", file)
            val share = Intent(Intent.ACTION_SEND).apply {
                type = "application/x-ndjson"
                putExtra(Intent.EXTRA_STREAM, uri)
                putExtra(Intent.EXTRA_SUBJECT, "SL Sinhala AI reviewed training dataset")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            startActivity(Intent.createChooser(share, "පුහුණු දත්ත ගොනුව Share / Save කරන්න"))
        } catch (e: Exception) {
            Toast.makeText(this, "Dataset export අසාර්ථකයි: " + e.message, Toast.LENGTH_LONG).show()
        }
    }
    private fun buildChat() {
        content.addView(label("CONVERSATION INTERFACE", 10f, cyan, true))
        content.addView(label("AI Chat  /  සංවාදය", 22f, white, true), margin(0, 5, 0, 12))
        val scroll = ScrollView(this).apply { isFillViewport = false }
        chatBox = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(chatBox)
        content.addView(scroll, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        restoreHistory()
        val composer = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(8), dp(5), dp(5), dp(5))
            background = shape(panel2, 18)
        }
        input = EditText(this).apply {
            hint = "Type in Sinhala or English..."
            textSize = 14f
            setTextColor(white)
            setHintTextColor(muted)
            setSingleLine(false)
            minLines = 1
            maxLines = 3
            background = null
            setPadding(dp(10), dp(8), dp(8), dp(8))
        }
        composer.addView(input, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val send = TextView(this).apply {
            text = "➤"
            textSize = 20f
            gravity = Gravity.CENTER
            setTextColor(bg)
            background = shape(cyan, 14)
            setOnClickListener { sendMessage() }
        }
        composer.addView(send, LinearLayout.LayoutParams(dp(46), dp(46)))
        content.addView(composer, margin(0, 10, 0, 4))
        content.addView(label("LOCAL MIND  ·  ON-DEVICE CORE", 9f, cyan, false), margin(4, 4, 0, 0))
    }

    /** Our own trained model, running on this phone. */
    private fun buildModelPage() {
        content.addView(label("OUR OWN MODEL", 10f, cyan, true))
        content.addView(label("මගේ Model එක", 22f, white, true), margin(0, 5, 0, 6))
        content.addView(label("මේක මුල සිට පුහුණු වෙන පොඩි model එකක්. වාක්‍ය ලියයි, ඒත් කරුණු බොහෝවිට වැරදියි. " +
            "Internet ඕන model එක download කරන්න විතරයි. (Wikipedia, Wikibooks, Wiktionary; CC BY-SA 4.0)", 12f, muted, false), margin(0, 0, 0, 10))
        val status = label(if (modelStore.exists()) "Model එක phone එකේ තියෙනවා." else "තවම download කරලා නැහැ (60 MB දක්වා).", 12f, cyan, false)
        val download = Button(this).apply { text = if (modelStore.exists()) "අලුත් model එක ගන්න" else "Model එක download කරන්න" }
        val box = EditText(this).apply {
            hint = "උදා: ශ්‍රී ලංකාව"
            textSize = 15f
            setTextColor(white)
            setHintTextColor(muted)
            minLines = 2
            background = shape(panel2, 14)
            setPadding(dp(12), dp(10), dp(12), dp(10))
        }
        val write = Button(this).apply { text = "දිගටම ලියන්න" }
        val ask = Button(this).apply { text = "ප්‍රශ්නයක් අහන්න" }
        val stop = Button(this).apply { text = "නවත්වන්න" }
        val output = label("", 15f, white, false).apply { setTextIsSelectable(true) }
        val judge = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            visibility = View.GONE
        }
        val right = Button(this).apply { text = "✓ හරි" }
        val wrong = Button(this).apply { text = "✗ වැරදි" }
        judge.addView(right, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        judge.addView(wrong, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val tally = label(marks.summary(), 12f, muted, false)
        val copy = Button(this).apply { text = "ලකුණු copy කරන්න" }
        fun mark(correct: Boolean) {
            val answered = lastAnswer ?: return
            marks.add(answered.question, answered.answer, correct, answered.step)
            lastAnswer = null
            judge.visibility = View.GONE
            tally.text = marks.summary()
        }
        right.setOnClickListener { mark(true) }
        wrong.setOnClickListener { mark(false) }
        copy.setOnClickListener {
            val clipboard = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
            clipboard.setPrimaryClip(ClipData.newPlainText("marks", marks.export()))
            Toast.makeText(this, "Copy වුණා. Chat එකකට paste කරන්න පුළුවන්.", Toast.LENGTH_LONG).show()
        }
        download.setOnClickListener { downloadModel(status) }
        write.setOnClickListener {
            judge.visibility = View.GONE
            runModel(box.text.toString().trim(), false, status, output) {}
        }
        ask.setOnClickListener {
            judge.visibility = View.GONE
            runModel(box.text.toString().trim(), true, status, output) { judge.visibility = View.VISIBLE }
        }
        stop.setOnClickListener { modelRequest++ }
        content.addView(status, margin(0, 0, 0, 6))
        content.addView(download, margin(0, 0, 0, 10))
        content.addView(box, margin(0, 0, 0, 8))
        content.addView(write, margin(0, 0, 0, 0))
        content.addView(ask, margin(0, 0, 0, 0))
        content.addView(stop, margin(0, 0, 0, 10))
        content.addView(output)
        content.addView(judge, margin(0, 8, 0, 0))
        content.addView(tally, margin(0, 8, 0, 0))
        content.addView(copy, margin(0, 4, 0, 0))
    }

    private fun downloadModel(status: TextView) {
        if (modelBusy) return
        modelBusy = true
        status.text = "Download වෙනවා..."
        Thread {
            val message = try {
                runOnUiThread { model = null } // two models at once may not fit in memory
                val loaded = modelStore.download { percent -> runOnUiThread { status.text = "Download වෙනවා... $percent%" } }
                runOnUiThread { model = loaded }
                "Model එක ලැබුණා. පුහුණු පියවර: ${loaded.step}"
            } catch (e: IllegalStateException) {
                e.message ?: "Download අසාර්ථකයි."
            } catch (_: Exception) {
                "Download අසාර්ථකයි. Internet බලලා නැවත උත්සාහ කරන්න."
            } catch (_: OutOfMemoryError) {
                "Phone එකේ memory මදි."
            }
            runOnUiThread {
                status.text = message
                modelBusy = false
            }
        }.start()
    }

    private fun runModel(text: String, question: Boolean, status: TextView, output: TextView, answered: () -> Unit) {
        if (text.isEmpty() || modelBusy) return
        if (!modelStore.exists()) {
            status.text = "මුලින් model එක download කරන්න."
            return
        }
        modelBusy = true
        val request = ++modelRequest
        val loaded = model
        lastAnswer = null
        status.text = "Model එක ලියනවා..."
        output.text = ""
        Thread {
            var message: String
            try {
                val ready = loaded ?: modelStore.load()
                runOnUiThread { model = ready }
                // The question form must match app/qa_data.py.
                val prompt = if (question) "ප්‍රශ්නය: $text\nපිළිතුර:" else text
                val result = ready.generate(prompt, 120, if (question) 0f else 0.8f, question) { reply ->
                    runOnUiThread { output.text = if (question) reply.trim() else text + reply }
                    request == modelRequest
                }
                if (question && request == modelRequest) {
                    runOnUiThread {
                        lastAnswer = Answer(text, result.trim(), ready.step)
                        answered()
                    }
                }
                message = "ඉවරයි. පුහුණු පියවර: ${ready.step}"
            } catch (_: Exception) {
                message = "Model එක දුවවන්න බැරි වුණා. නැවත download කරන්න."
            } catch (_: OutOfMemoryError) {
                message = "Phone එකේ memory මදි."
            }
            runOnUiThread {
                status.text = message
                modelBusy = false
            }
        }.start()
    }

    private fun sendMessage() {
        val message = input.text.toString().trim()
        if (message.isEmpty()) return
        addMessage("YOU  /  ඔබ", message, true)
        saveMessage("YOU  /  ඔබ", message)
        input.setText("")
        val thinking = label("දේශීය මොළය විශ්ලේෂණය කරයි... / Local thinking...", 12f, cyan, false)
        chatBox.addView(thinking, margin(0, 8, 0, 8))
        Thread {
            try {
                val answer = localMind.think(message)
                runOnUiThread {
                    chatBox.removeView(thinking)
                    addAiMessage(message, answer)
                    saveMessage("SL SINHALA AI", answer)
                }
            } catch (e: Exception) {
                runOnUiThread {
                    chatBox.removeView(thinking)
                    addMessage("SL SINHALA AI  /  LOCAL CORE", "දේශීය මොළයේ දෝෂයක්: ${e.message ?: "Unknown error"}", false)
                }
            }
        }.start()
    }

    private fun addMessage(sender: String, message: String, mine: Boolean) {
        val bubble = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(11), dp(14), dp(11))
            background = shape(if (mine) Color.rgb(35, 56, 91) else panel, 16)
        }
        bubble.addView(label(sender, 9f, if (mine) cyan else purple, true))
        bubble.addView(label(message, 14f, white, false), margin(0, 5, 0, 0))
        val params = LinearLayout.LayoutParams(
            if (mine) (resources.displayMetrics.widthPixels * 0.78f).toInt() else ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        )
        params.gravity = if (mine) Gravity.END else Gravity.START
        params.setMargins(0, dp(5), 0, dp(5))
        chatBox.addView(bubble, params)
    }


    private fun addAiMessage(question: String, answer: String) {
        val bubble = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(11), dp(14), dp(11))
            background = shape(panel, 16)
        }
        bubble.addView(label("SL SINHALA AI", 9f, purple, true))
        bubble.addView(label(answer, 14f, white, false), margin(0, 5, 0, 0))
        val actions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(8), 0, 0)
        }
        val good = TextView(this).apply {
            text = "👍 හොඳ පිළිතුරක්"
            textSize = 11f
            setTextColor(cyan)
            setPadding(dp(8), dp(7), dp(8), dp(7))
            setOnClickListener {
                learningCore.recordFeedback(question, answer, null, true)
                text = "✓ සුරැකුවා"
                isEnabled = false
                Toast.makeText(this@MainActivity, "මානව අනුමත උදාහරණයක් ලෙස සුරැකුවා.", Toast.LENGTH_SHORT).show()
            }
        }
        val bad = TextView(this).apply {
            text = "✎ නිවැරදි කරන්න"
            textSize = 11f
            setTextColor(Color.rgb(255, 190, 110))
            setPadding(dp(10), dp(7), dp(8), dp(7))
            setOnClickListener {
                val correction = EditText(this@MainActivity).apply {
                    hint = "නිවැරදි සිංහල පිළිතුර මෙතැන ලියන්න"
                    setTextColor(white)
                    setHintTextColor(muted)
                    minLines = 3
                    maxLines = 7
                }
                AlertDialog.Builder(this@MainActivity)
                    .setTitle("AI පිළිතුර නිවැරදි කරමු")
                    .setMessage("ඔබ ලබාදෙන නිවැරදි කිරීම පුහුණු දත්ත ලෙස මෙම දුරකථනයේ සුරැකේ.")
                    .setView(correction)
                    .setNegativeButton("අවලංගු කරන්න", null)
                    .setPositiveButton("නිවැරදි කිරීම සුරකින්න") { _, _ ->
                        val corrected = correction.text.toString().trim()
                        if (corrected.isNotEmpty()) {
                            learningCore.recordFeedback(question, answer, corrected, false)
                            Toast.makeText(this@MainActivity, "නිවැරදි උදාහරණය සුරැකුවා.", Toast.LENGTH_SHORT).show()
                        } else {
                            Toast.makeText(this@MainActivity, "නිවැරදි පිළිතුර ලියන්න.", Toast.LENGTH_SHORT).show()
                        }
                    }
                    .show()
            }
        }
        actions.addView(good)
        actions.addView(bad)
        bubble.addView(actions)
        val params = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        params.setMargins(0, dp(5), 0, dp(5))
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
            addMessage("SL SINHALA AI", "ආයුබෝවන්! අපේම AI පද්ධතිය ගොඩනැගීමේ ගමනට සාදරයෙන් පිළිගනිමු. ඔබට සිංහලෙන් හෝ English වලින් ප්‍රශ්න අහන්න පුළුවන්.", false)
            return
        }
        history.lineSequence().filter { it.contains("|") }.forEach {
            val parts = it.split("|", limit = 2)
            if (parts.size == 2) addMessage(parts[0], parts[1], parts[0].startsWith("YOU"))
        }
    }

    private fun buildInfoPage(kicker: String, title: String, description: String, items: List<Pair<String, String>>) {
        content.addView(label(kicker, 10f, cyan, true))
        content.addView(label(title, 23f, white, true), margin(0, 5, 0, 5))
        content.addView(label(description, 13f, muted, false), margin(0, 0, 0, 16))
        items.forEachIndexed { index, item ->
            val c = card()
            c.orientation = LinearLayout.HORIZONTAL
            c.gravity = Gravity.CENTER_VERTICAL
            val num = label("%02d".format(index + 1), 12f, cyan, true)
            c.addView(num, LinearLayout.LayoutParams(dp(40), ViewGroup.LayoutParams.WRAP_CONTENT))
            val textCol = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
            textCol.addView(label(item.first, 14f, white, true))
            textCol.addView(label(item.second, 11f, muted, false), margin(0, 4, 0, 0))
            c.addView(textCol, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
            content.addView(c, margin(0, 0, 0, 9))
        }
        val foot = card()
        foot.addView(label("DEVELOPMENT ROADMAP", 10f, purple, true))
        foot.addView(label("මෙම කොටස UI සැලසුමක් පමණයි. අදාළ backend සහ ක්‍රියාකාරීත්වය අදියරෙන් අදියර සම්බන්ධ කරමු.", 12f, muted, false), margin(0, 7, 0, 0))
        content.addView(foot, margin(0, 7, 0, 0))
    }

    private fun navigation(selected: String): View {
        val scroll = HorizontalScrollView(this).apply { isHorizontalScrollBarEnabled = false }
        val bar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(8), 0, dp(4))
        }
        val pages = listOf("Dashboard", "Chat", "Model", "Core", "Evolution", "Research", "Skills", "Memory", "Revenue", "Security")
        pages.forEach { page ->
            val active = page == selected
            val button = TextView(this).apply {
                text = when (page) {
                    "Dashboard" -> "⌂  Home"
                    "Chat" -> "◉  Chat"
                    "Model" -> "✦  My Model"
                    "Core" -> "◈  Core Brain"
                    "Evolution" -> "↗  Evolution"
                    "Research" -> "⌕  Research"
                    "Skills" -> "✧  Skills"
                    "Memory" -> "▣  Memory"
                    "Revenue" -> "$  Revenue"
                    else -> "◇  Safety"
                }
                textSize = 11f
                gravity = Gravity.CENTER
                setTextColor(if (active) bg else muted)
                setPadding(dp(13), dp(11), dp(13), dp(11))
                background = shape(if (active) cyan else panel, 16)
                setOnClickListener { showPage(page) }
            }
            bar.addView(button, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(42)).apply { rightMargin = dp(7) })
        }
        scroll.addView(bar)
        return scroll
    }

    private fun card(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(14), dp(13), dp(14), dp(13))
        background = GradientDrawable(GradientDrawable.Orientation.TL_BR, intArrayOf(Color.rgb(27, 39, 72), Color.rgb(17, 27, 52))).apply {
            cornerRadius = dp(18).toFloat()
            setStroke(dp(1), Color.argb(75, 100, 180, 220))
        }
        elevation = dp(2).toFloat()
    }

    private fun label(text: String, size: Float, color: Int, bold: Boolean): TextView =
        TextView(this).apply {
            this.text = text
            textSize = size
            setTextColor(color)
            if (bold) setTypeface(null, Typeface.BOLD)
        }

    private fun shape(color: Int, radius: Int): GradientDrawable =
        GradientDrawable().apply {
            setColor(color)
            cornerRadius = dp(radius).toFloat()
        }

    private fun shape(orientation: GradientDrawable.Orientation, colors: IntArray, radius: Int): GradientDrawable =
        GradientDrawable(orientation, colors).apply { cornerRadius = dp(radius).toFloat() }

    private fun margin(left: Int, top: Int, right: Int, bottom: Int) =
        LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
            setMargins(dp(left), dp(top), dp(right), dp(bottom))
        }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}
