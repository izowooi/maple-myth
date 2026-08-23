package com.izowooi.maplemyth.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class ProductionContentIntegrityTest {
    @Test
    fun bundledContent_matches365DayContractWhenSupplied() {
        val assetRoot = listOf(
            File("../shared/app-assets"),
            File("../../shared/app-assets"),
            File("shared/app-assets"),
            File("src/main/assets"),
            File("app/src/main/assets"),
        ).firstOrNull { File(it, AssetMythRepository.CONTENT_PATH).isFile }
            ?: File("../shared/app-assets")
        val contentFile = File(assetRoot, AssetMythRepository.CONTENT_PATH)
        assertTrue(
            "최종 콘텐츠 파일이 필요합니다: ${contentFile.path}",
            contentFile.isFile,
        )

        val figures = MythContentParser.parse(contentFile.readText())
        val imageDirectory = File(assetRoot, AssetMythRepository.IMAGE_DIRECTORY)
        val images = imageDirectory.listFiles()
            ?.filter { it.isFile }
            ?.mapTo(mutableSetOf()) { it.name }
            .orEmpty()
        val errors = MythContentValidator.validate(figures, images)

        assertTrue(errors.joinToString("\n"), errors.isEmpty())
        assertEquals(1, figures.map { it.imageModification }.toSet().size)
        val slugs = figures.mapTo(mutableSetOf()) { it.slug.lowercase() }
        assertTrue(
            "필수 대표 인물이 누락됐습니다: ${REQUIRED_CORE_FIGURES - slugs}",
            slugs.containsAll(REQUIRED_CORE_FIGURES),
        )
    }

    private companion object {
        val REQUIRED_CORE_FIGURES = setOf("zeus", "hera", "hermes", "achilles", "odysseus")
    }
}
