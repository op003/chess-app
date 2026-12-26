package com.gambitmaster.overlay

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class BotPersonality(
    val id: String,
    val name: String,
    val description: String,
    val defaultDepth: Int
)

data class BotMove(
    val move: String,
    val san: String,
    val fenAfter: String,
    val comment: String,
    val evalCp: Int,
    val depth: Int,
    val isBook: Boolean = false,
    val bookName: String? = null
)

class ApiClient(private val baseUrl: String = DEFAULT_BASE_URL) {
    companion object {
        const val DEFAULT_BASE_URL =
            "https://chess-app-production-a7fa8889.up.railway.app"
    }

    private suspend fun request(path: String, method: String = "GET", body: String? = null): String =
        withContext(Dispatchers.IO) {
            val connection = (URL(baseUrl.trimEnd('/') + path).openConnection() as HttpURLConnection)
            try {
                connection.requestMethod = method
                connection.connectTimeout = 12_000
                connection.readTimeout = 20_000
                connection.setRequestProperty("Accept", "application/json")
                if (body != null) {
                    connection.doOutput = true
                    connection.setRequestProperty("Content-Type", "application/json")
                    connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                }
                val code = connection.responseCode
                val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                val text = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
                if (code !in 200..299) error("Backend HTTP $code: $text")
                text
            } finally {
                connection.disconnect()
            }
        }

    suspend fun getPersonalities(): List<BotPersonality> {
        val json = JSONObject(request("/api/personalities"))
        val array: JSONArray = json.optJSONArray("personalities") ?: JSONArray()
        return (0 until array.length()).mapNotNull { index ->
            val item = array.optJSONObject(index) ?: return@mapNotNull null
            BotPersonality(
                id = item.optString("id"),
                name = item.optString("name"),
                description = item.optString("description"),
                defaultDepth = item.optInt("default_depth", 4)
            )
        }
    }

    suspend fun getBotMove(
        fen: String,
        personality: String,
        depth: Int = 4,
        moves: List<String> = emptyList(),
        era: String? = null,
        elo: Float? = null
    ): BotMove {
        val body = JSONObject().apply {
            put("fen", fen)
            put("personality", personality)
            put("depth", depth)
            put("moves", JSONArray(moves))
            if (era != null) put("era", era)
            if (elo != null) put("elo", elo.toDouble())
        }
        val json = JSONObject(request("/api/bot/move", "POST", body.toString()))
        return BotMove(
            move = json.optString("move"),
            san = json.optString("san"),
            fenAfter = json.optString("fen_after"),
            comment = json.optString("comment"),
            evalCp = json.optInt("eval_cp", 0),
            depth = json.optInt("depth", depth),
            isBook = json.optBoolean("is_book", false),
            bookName = json.optString("gambit_name", "").takeIf { it.isNotBlank() }
        )
    }

    suspend fun health(path: String): JSONObject =
        JSONObject(request(path))

    // v0.3.1: multi-line analysis — Multi-PV (Stockfish) / top-human moves (Maia)
    suspend fun getAnalysisLines(
        fen: String,
        lines: Int = 3,
        engine: String = "stockfish",
        elo: Float? = null
    ): List<AnalysisLine> {
        val body = JSONObject().apply {
            put("fen", fen)
            put("lines", lines)
            put("engine", engine)
            if (elo != null) put("elo", elo.toDouble())
        }
        val json = JSONObject(request("/api/analysis/lines", "POST", body.toString()))
        val array = json.optJSONArray("lines") ?: JSONArray()
        return (0 until array.length()).mapNotNull { index ->
            val o = array.optJSONObject(index) ?: return@mapNotNull null
            AnalysisLine(
                multipv = o.optInt("multipv", 0),
                uci = o.optString("uci"),
                san = o.optString("san"),
                evalCp = if (o.has("eval_cp") && !o.isNull("eval_cp")) o.optInt("eval_cp") else null,
                share = if (o.has("share") && !o.isNull("share")) o.optDouble("share") else null,
                depth = if (o.has("depth") && !o.isNull("depth")) o.optInt("depth") else null
            )
        }
    }
}

data class AnalysisLine(
    val multipv: Int,
    val uci: String,
    val san: String,
    val evalCp: Int?,
    val share: Double?,
    val depth: Int?
)
