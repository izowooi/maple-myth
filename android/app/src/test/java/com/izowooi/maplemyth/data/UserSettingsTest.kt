package com.izowooi.maplemyth.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class UserSettingsTest {
    @Test
    fun defaultsAreComfortableAndPrivate() {
        val settings = UserSettings()

        assertEquals(FontScalePreference.NORMAL, settings.fontScale)
        assertEquals(ContentLevel.SIMPLE, settings.contentLevel)
        assertEquals(ThemePreference.SYSTEM, settings.theme)
        assertFalse(settings.notificationsEnabled)
        assertTrue(settings.favoriteIds.isEmpty())
    }

    @Test
    fun labelsMatchSettingsUiCopy() {
        assertEquals(listOf("보통", "크게", "더 크게"), FontScalePreference.entries.map { it.label })
        assertEquals(listOf("쉬운 설명", "상세 설명"), ContentLevel.entries.map { it.label })
        assertEquals(listOf("시스템", "라이트", "다크"), ThemePreference.entries.map { it.label })
    }
}
