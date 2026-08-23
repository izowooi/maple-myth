package com.izowooi.maplemyth.data

import com.izowooi.maplemyth.data.model.MythFigure
import org.junit.Assert.assertTrue
import org.junit.Test

class MythContentValidatorTest {
    @Test
    fun acceptsComplete365DayContract() {
        val figures = (1..365).map(::validFigure)
        val images = figures.mapTo(mutableSetOf()) { it.imageAsset }

        assertTrue(MythContentValidator.validate(figures, images).isEmpty())
    }

    @Test
    fun reportsDuplicateDayMissingImageAndMissingDescriptions() {
        val figures = (1..365).map(::validFigure).toMutableList()
        figures[1] = figures[1].copy(
            dayIndex = 1,
            simpleDescription = "",
            imageAsset = "missing.webp",
            imageModification = "",
        )

        val errors = MythContentValidator.validate(figures, setOf("figure-1.webp"))

        assertTrue(errors.any { "중복 dayIndex" in it })
        assertTrue(errors.any { "누락 dayIndex" in it })
        assertTrue(errors.any { "simpleDescription" in it })
        assertTrue(errors.any { "missing.webp" in it })
        assertTrue(errors.any { "imageModification" in it })
    }

    private fun validFigure(dayIndex: Int) = MythFigure(
        id = "figure-$dayIndex",
        slug = "figure-$dayIndex",
        dayIndex = dayIndex,
        nameKo = "인물 $dayIndex",
        nameEn = "Figure $dayIndex",
        romanName = "",
        category = "신",
        oneLine = "한 줄 소개",
        simpleDescription = "어린이를 위한 쉬운 설명",
        detailedDescription = "어른을 위한 자세한 설명",
        imageAsset = "figure-$dayIndex.webp",
        imageAltKo = "인물 ${dayIndex}을 그린 고전 미술 작품",
        aliases = emptyList(),
        tags = listOf("테스트"),
        sourceUrl = "https://example.test/figure-$dayIndex",
        imageSourceUrl = "https://example.test/figure-$dayIndex.webp",
        imageAttribution = "Example",
        imageLicense = "Public domain",
        imageLicenseUrl = "https://creativecommons.org/publicdomain/mark/1.0/",
        imageModification = "Commons 원본을 최대 960 px 폭으로 축소하고 WebP로 재인코딩했습니다.",
    )
}
