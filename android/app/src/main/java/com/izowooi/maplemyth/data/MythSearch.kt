package com.izowooi.maplemyth.data

import com.izowooi.maplemyth.data.model.MythFigure
import java.util.Locale

object MythSearch {
    const val ALL_CATEGORIES = "전체"
    const val ALL_TAGS = "전체"

    fun filter(
        figures: List<MythFigure>,
        query: String,
        category: String,
        tag: String = ALL_TAGS,
    ): List<MythFigure> {
        val normalizedQuery = query.trim().lowercase(Locale.KOREAN)
        return figures.filter { figure ->
            val categoryMatches = category == ALL_CATEGORIES || figure.category == category
            val tagMatches = tag == ALL_TAGS || tag in figure.tags
            val queryMatches = normalizedQuery.isEmpty() || figure.searchableText()
                .lowercase(Locale.KOREAN)
                .contains(normalizedQuery)
            categoryMatches && tagMatches && queryMatches
        }.sortedBy { it.nameKo }
    }

    fun categories(figures: List<MythFigure>): List<String> {
        return listOf(ALL_CATEGORIES) + figures.map { it.category }.distinct().sorted()
    }

    fun tags(figures: List<MythFigure>): List<String> {
        return listOf(ALL_TAGS) + figures.flatMap { it.tags }.distinct().sorted()
    }

    private fun MythFigure.searchableText(): String = buildString {
        append(nameKo)
        append(' ')
        append(nameEn)
        append(' ')
        append(romanName)
        append(' ')
        append(category)
        append(' ')
        append(aliases.joinToString(" "))
        append(' ')
        append(tags.joinToString(" "))
        append(' ')
        append(oneLine)
        append(' ')
        append(simpleDescription)
        append(' ')
        append(detailedDescription)
    }
}
