package com.izowooi.maplemyth.data.model

data class MythFigure(
    val id: String,
    val slug: String,
    val dayIndex: Int,
    val nameKo: String,
    val nameEn: String,
    val romanName: String,
    val category: String,
    val oneLine: String,
    val simpleDescription: String,
    val detailedDescription: String,
    val imageAsset: String,
    val imageAltKo: String,
    val aliases: List<String>,
    val tags: List<String>,
    val sourceUrl: String,
    val imageSourceUrl: String,
    val imageAttribution: String,
    val imageLicense: String,
    val imageLicenseUrl: String = "",
    val imageModification: String,
) {
    val categoryLabel: String
        get() = when (category.lowercase()) {
            "deity", "god", "goddess" -> "신"
            "hero" -> "영웅"
            "monster", "creature" -> "괴물"
            "spirit", "nymph" -> "정령"
            "animal" -> "동물"
            "mortal", "human", "king", "queen" -> "인물"
            else -> category
        }
}

fun String.mythTagLabel(): String = when (this) {
    "aeneid" -> "아이네이스"
    "amazons" -> "아마존"
    "argonautica" -> "아르고호 원정"
    "calydonian-hunt" -> "칼리돈 멧돼지 사냥"
    "crete" -> "크레타"
    "danaiids" -> "다나오스의 딸들"
    "familiar-media" -> "대중 매체"
    "famous-myths-and-aeneid" -> "유명 신화·아이네이스"
    "fates" -> "운명의 여신들"
    "flood-myth" -> "대홍수"
    "founding-of-rome" -> "로마 건국"
    "heracles-cycle" -> "헤라클레스 이야기"
    "house-of-atreus" -> "아트레우스 가문"
    "major-deities" -> "주요 신들"
    "muses" -> "무사이"
    "oceanids" -> "오케아니스"
    "odyssey" -> "오디세이아"
    "olympians" -> "올림포스 신들"
    "origins-and-titans" -> "창세와 티탄"
    "orpheus-cycle" -> "오르페우스 이야기"
    "perseus-cycle" -> "페르세우스 이야기"
    "pleiades" -> "플레이아데스"
    "primordial" -> "태초의 신들"
    "roman-deities" -> "로마의 신들"
    "roman-equivalents" -> "로마식 이름"
    "roman-myth" -> "로마 신화"
    "sirens" -> "세이렌"
    "theban-cycle" -> "테바이 이야기"
    "theseus-cycle" -> "테세우스 이야기"
    "titans" -> "티탄"
    "trojan-war" -> "트로이 전쟁"
    "underworld" -> "저승"
    else -> replace('-', ' ')
}
