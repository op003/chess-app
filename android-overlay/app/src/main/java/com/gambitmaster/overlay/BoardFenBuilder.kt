package com.gambitmaster.overlay

/** Builds a six-field FEN from 8x8 recognized ranks and explicitly supplied game state. */
data class FenMetadata(
    val sideToMove: Char,
    val castling: String,
    val enPassant: String = "-",
    val halfmoveClock: Int = 0,
    val fullmoveNumber: Int = 1
) {
    fun validate(): String? {
        if (sideToMove !in listOf('w', 'b')) return "เลือกฝ่ายที่ถึงตาเดินเป็นขาวหรือดำ"
        if (castling != "-" && (castling.any { it !in "KQkq" } || castling.toSet().size != castling.length))
            return "สิทธิ์เข้าป้อมต้องเป็น KQkq หรือ - โดยไม่ซ้ำ"
        if (enPassant != "-" && !Regex("^[a-h][36]$").matches(enPassant))
            return "ช่อง en passant ต้องเป็น - หรือช่อง a-h ตามด้วย 3/6"
        if (halfmoveClock < 0) return "halfmove ต้องไม่น้อยกว่า 0"
        if (fullmoveNumber < 1) return "fullmove ต้องเริ่มตั้งแต่ 1"
        return null
    }
}

object BoardFenBuilder {
    /**
     * ranks are ordered rank 8 down to rank 1; each cell is a FEN piece char or null.
     * No piece prediction is performed here.
     */
    fun build(ranks: List<List<Char?>>, metadata: FenMetadata): String {
        require(ranks.size == 8 && ranks.all { it.size == 8 }) { "กระดานต้องมี 8 แถว 8 คอลัมน์" }
        require(metadata.validate() == null) { metadata.validate() ?: "ข้อมูล FEN ไม่ถูกต้อง" }
        val allowed = "pnbrqkPNBRQK"
        val placement = ranks.joinToString("/") { rank ->
            require(rank.all { it == null || it in allowed }) { "พบสัญลักษณ์ตัวหมากไม่ถูกต้อง" }
            buildString {
                var empty = 0
                for (piece in rank) {
                    if (piece == null) empty++
                    else {
                        if (empty > 0) { append(empty); empty = 0 }
                        append(piece)
                    }
                }
                if (empty > 0) append(empty)
            }
        }
        return listOf(
            placement,
            metadata.sideToMove.toString(),
            metadata.castling,
            metadata.enPassant,
            metadata.halfmoveClock.toString(),
            metadata.fullmoveNumber.toString()
        ).joinToString(" ").also { fen ->
            require(FenValidator.validate(fen) == null) { FenValidator.validate(fen) ?: "FEN ไม่ถูกต้อง" }
        }
    }
}
