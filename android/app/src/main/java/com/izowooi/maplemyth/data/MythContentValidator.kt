package com.izowooi.maplemyth.data

import com.izowooi.maplemyth.data.model.MythFigure

object MythContentValidator {
    fun validate(
        figures: List<MythFigure>,
        availableImages: Set<String>? = null,
    ): List<String> = buildList {
        if (figures.size != MythDayMapper.DAYS_IN_CONTENT_YEAR) {
            add("인물은 정확히 365명이어야 합니다. 현재 ${figures.size}명입니다.")
        }

        val duplicateIds = figures.groupingBy { it.id }.eachCount().filterValues { it > 1 }.keys
        if (duplicateIds.isNotEmpty()) {
            add("중복 id: ${duplicateIds.sorted().take(8).joinToString()}")
        }

        val duplicateSlugs = figures.groupingBy { it.slug }.eachCount().filterValues { it > 1 }.keys
        if (duplicateSlugs.isNotEmpty()) {
            add("중복 slug: ${duplicateSlugs.sorted().take(8).joinToString()}")
        }

        val duplicateDays = figures.groupingBy { it.dayIndex }.eachCount().filterValues { it > 1 }.keys
        if (duplicateDays.isNotEmpty()) {
            add("중복 dayIndex: ${duplicateDays.sorted().take(12).joinToString()}")
        }

        val expectedDays = (1..MythDayMapper.DAYS_IN_CONTENT_YEAR).toSet()
        val actualDays = figures.mapTo(mutableSetOf()) { it.dayIndex }
        val missingDays = (expectedDays - actualDays).sorted()
        val outOfRangeDays = (actualDays - expectedDays).sorted()
        if (missingDays.isNotEmpty()) add("누락 dayIndex: ${missingDays.take(12).joinToString()}")
        if (outOfRangeDays.isNotEmpty()) add("범위 밖 dayIndex: ${outOfRangeDays.take(12).joinToString()}")

        figures.forEachIndexed { index, figure ->
            val label = "figures[$index](${figure.id})"
            if (!figure.slug.matches(SAFE_SLUG)) {
                add("$label: slug는 영문 소문자, 숫자, hyphen, underscore만 허용합니다.")
            }
            if (figure.nameKo.isBlank()) add("$label: nameKo가 비어 있습니다.")
            if (figure.nameEn.isBlank()) add("$label: nameEn이 비어 있습니다.")
            if (figure.category.isBlank()) add("$label: category가 비어 있습니다.")
            if (figure.oneLine.isBlank()) add("$label: oneLine이 비어 있습니다.")
            if (figure.simpleDescription.isBlank()) add("$label: simpleDescription이 비어 있습니다.")
            if (figure.detailedDescription.isBlank()) add("$label: detailedDescription이 비어 있습니다.")
            if (figure.imageAltKo.isBlank()) add("$label: imageAltKo가 비어 있습니다.")
            if (!isSafeAssetName(figure.imageAsset)) {
                add("$label: imageAsset은 images 바로 아래의 안전한 파일명이어야 합니다.")
            } else if (availableImages != null && figure.imageAsset !in availableImages) {
                add("$label: images/${figure.imageAsset} 파일이 없습니다.")
            }
            if (figure.imageSourceUrl.isBlank()) add("$label: imageSourceUrl이 비어 있습니다.")
            if (figure.imageAttribution.isBlank()) add("$label: imageAttribution이 비어 있습니다.")
            if (figure.imageLicense.isBlank()) add("$label: imageLicense가 비어 있습니다.")
            if (figure.imageModification.isBlank()) add("$label: imageModification이 비어 있습니다.")
            if (!figure.imageLicenseUrl.isHttpsUrl()) {
                add("$label: imageLicenseUrl은 HTTPS URL이어야 합니다.")
            }
            if (!figure.sourceUrl.isHttpsUrl()) {
                add("$label: sourceUrl은 HTTPS URL이어야 합니다.")
            }
            if (!figure.imageSourceUrl.isHttpsUrl()) {
                add("$label: imageSourceUrl은 HTTPS URL이어야 합니다.")
            }
        }
    }

    private fun isSafeAssetName(name: String): Boolean {
        return name.isNotBlank() &&
            '/' !in name &&
            '\\' !in name &&
            ".." !in name &&
            (name.endsWith(".webp", ignoreCase = true) ||
                name.endsWith(".png", ignoreCase = true) ||
                name.endsWith(".jpg", ignoreCase = true) ||
                name.endsWith(".jpeg", ignoreCase = true))
    }

    private val SAFE_SLUG = Regex("[a-z0-9]+(?:[-_][a-z0-9]+)*")

    private fun String.isHttpsUrl(): Boolean = startsWith("https://") && length > "https://".length
}
