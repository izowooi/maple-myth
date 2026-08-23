package com.izowooi.maplemyth.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class MythContentParserTest {
    @Test
    fun parsesVersionedContentAndNestedProvenance() {
        val figures = MythContentParser.parse(
            """
            {
              "version": 1,
              "figures": [
                {
                  "id": "zeus",
                  "slug": "zeus",
                  "dayIndex": 1,
                  "nameKo": "제우스",
                  "nameEn": "Zeus",
                  "romanName": "Jupiter",
                  "category": "올림포스 신",
                  "oneLine": "번개와 하늘의 신",
                  "simpleDescription": "쉬운 설명",
                  "detailedDescription": "상세 설명",
                  "imageAltKo": "번개를 든 제우스 석상",
                  "imageModification": "Commons 원본을 최대 960 px 폭으로 축소하고 WebP로 재인코딩했습니다.",
                  "aliases": ["유피테르"],
                  "tags": ["번개", "올림포스"],
                  "wikipedia": {"url": "https://example.test/zeus"},
                  "image": {
                    "sourceUrl": "https://example.test/zeus.webp",
                    "attribution": "Example Museum",
                    "license": "Public domain",
                    "licenseUrl": "https://creativecommons.org/publicdomain/mark/1.0/"
                  }
                }
              ]
            }
            """.trimIndent(),
        )

        assertEquals(1, figures.size)
        assertEquals("zeus.webp", figures.single().imageAsset)
        assertEquals("Jupiter", figures.single().romanName)
        assertEquals("Example Museum", figures.single().imageAttribution)
        assertEquals(
            "https://creativecommons.org/publicdomain/mark/1.0/",
            figures.single().imageLicenseUrl,
        )
    }

    @Test
    fun rejectsUnsupportedVersion() {
        assertThrows(MythContentFormatException::class.java) {
            MythContentParser.parse("""{"version":2,"figures":[]}""")
        }
    }

    @Test
    fun rejectsMissingVersion() {
        assertThrows(MythContentFormatException::class.java) {
            MythContentParser.parse("""{"figures":[]}""")
        }
    }

    @Test
    fun rejectsStringAndFractionalVersions() {
        listOf("\"1\"", "1.5").forEach { version ->
            assertThrows(MythContentFormatException::class.java) {
                MythContentParser.parse("""{"version":$version,"figures":[]}""")
            }
        }
    }

    @Test
    fun rejectsMissingImageAltInsteadOfGeneratingFallbackCopy() {
        assertThrows(MythContentFormatException::class.java) {
            MythContentParser.parse(
                """
                {
                  "version": 1,
                  "figures": [
                    {
                      "id": "zeus",
                      "slug": "zeus",
                      "dayIndex": 1,
                      "nameKo": "제우스",
                      "nameEn": "Zeus",
                      "category": "올림포스 신",
                      "oneLine": "번개와 하늘의 신",
                      "simpleDescription": "쉬운 설명",
                      "detailedDescription": "상세 설명"
                    }
                  ]
                }
                """.trimIndent(),
            )
        }
    }

    @Test
    fun rejectsMissingImageModificationNotice() {
        assertThrows(MythContentFormatException::class.java) {
            MythContentParser.parse(
                """
                {
                  "version": 1,
                  "figures": [
                    {
                      "id": "zeus",
                      "slug": "zeus",
                      "dayIndex": 1,
                      "nameKo": "제우스",
                      "nameEn": "Zeus",
                      "category": "올림포스 신",
                      "oneLine": "번개와 하늘의 신",
                      "simpleDescription": "쉬운 설명",
                      "detailedDescription": "상세 설명",
                      "imageAltKo": "번개를 든 제우스 석상"
                    }
                  ]
                }
                """.trimIndent(),
            )
        }
    }
}
