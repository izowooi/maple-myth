package com.izowooi.maplemyth.data

import com.izowooi.maplemyth.data.model.MythFigure
import org.junit.Assert.assertEquals
import org.junit.Test

class MythSearchTest {
    private val figures = listOf(
        figure("zeus", "제우스", "Zeus", "올림포스 신", listOf("유피테르"), listOf("번개")),
        figure("achilles", "아킬레우스", "Achilles", "영웅", listOf("아킬레스"), listOf("트로이 전쟁")),
    )

    @Test
    fun searchesKoreanEnglishAliasesAndTags() {
        assertEquals("zeus", MythSearch.filter(figures, "ZeUs", MythSearch.ALL_CATEGORIES).single().id)
        assertEquals("zeus", MythSearch.filter(figures, "유피테르", MythSearch.ALL_CATEGORIES).single().id)
        assertEquals("achilles", MythSearch.filter(figures, "트로이", MythSearch.ALL_CATEGORIES).single().id)
    }

    @Test
    fun combinesQueryWithCategory() {
        assertEquals(emptyList<MythFigure>(), MythSearch.filter(figures, "번개", "영웅"))
        assertEquals("achilles", MythSearch.filter(figures, "", "영웅").single().id)
    }

    @Test
    fun combinesQueryCategoryAndStoryTag() {
        assertEquals(
            "achilles",
            MythSearch.filter(figures, "아킬", "영웅", "트로이 전쟁").single().id,
        )
        assertEquals(
            emptyList<MythFigure>(),
            MythSearch.filter(figures, "아킬", "영웅", "번개"),
        )
    }

    @Test
    fun searchesStoryCopy() {
        val storyFigure = figures.single { it.id == "achilles" }.copy(
            detailedDescription = "파트로클로스의 죽음 뒤 전장으로 돌아왔습니다.",
        )

        assertEquals(
            "achilles",
            MythSearch.filter(listOf(storyFigure), "파트로클로스", MythSearch.ALL_CATEGORIES).single().id,
        )
    }

    private fun figure(
        id: String,
        nameKo: String,
        nameEn: String,
        category: String,
        aliases: List<String>,
        tags: List<String>,
    ) = MythFigure(
        id = id,
        slug = id,
        dayIndex = 1,
        nameKo = nameKo,
        nameEn = nameEn,
        romanName = "",
        category = category,
        oneLine = "소개",
        simpleDescription = "쉬운 설명",
        detailedDescription = "상세 설명",
        imageAsset = "$id.webp",
        imageAltKo = "${nameKo}를 그린 고전 미술 작품",
        aliases = aliases,
        tags = tags,
        sourceUrl = "",
        imageSourceUrl = "",
        imageAttribution = "",
        imageLicense = "",
        imageModification = "Commons 원본을 최대 960 px 폭으로 축소하고 WebP로 재인코딩했습니다.",
    )
}
