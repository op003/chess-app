package com.gambitmaster.overlay

/**
 * Validates the structural fields of a standard six-field FEN.
 * This is not a full chess legality check; python-chess on the backend remains authoritative.
 */
object FenValidator {
    fun validate(fen: String): String? {
        val fields = fen.trim().split(Regex("\\s+"))
        if (fields.size != 6) return "FEN ต้องมี 6 ส่วน"
        val ranks = fields[0].split("/")
        if (ranks.size != 8) return "ตำแหน่งหมากต้องมี 8 แถว"

        var whiteKings = 0
        var blackKings = 0
        for ((rankIndex, rank) in ranks.withIndex()) {
            var files = 0
            for (symbol in rank) {
                when {
                    symbol in '1'..'8' -> files += symbol.digitToInt()
                    symbol == 'K' -> { files++; whiteKings++ }
                    symbol == 'k' -> { files++; blackKings++ }
                    symbol in "pnbrqPNBRQ" -> files++
                    else -> return "พบอักขระหมากที่ไม่ถูกต้อง"
                }
            }
            if (files != 8) return "แถวที่ ${8-rankIndex} ต้องมี 8 ช่อง"
        }
        if (whiteKings != 1 || blackKings != 1) return "ต้องมีกษัตริย์สีขาวและสีดำอย่างละ 1 ตัว"
        if (fields[1] !in listOf("w", "b")) return "ตาฝ่ายเดินต้องเป็น w หรือ b"
        if (fields[2] != "-" && (fields[2].any { it !in "KQkq" } || fields[2].toSet().size != fields[2].length))
            return "สิทธิ์ castling ไม่ถูกต้อง"
        if (fields[3] != "-" && !Regex("^[a-h][36]$").matches(fields[3])) return "ช่อง en passant ไม่ถูกต้อง"
        if (fields[4].toIntOrNull()?.let { it >= 0 } != true) return "halfmove ต้องเป็นจำนวนเต็มตั้งแต่ 0"
        if (fields[5].toIntOrNull()?.let { it >= 1 } != true) return "fullmove ต้องเป็นจำนวนเต็มตั้งแต่ 1"
        return null
    }
}
