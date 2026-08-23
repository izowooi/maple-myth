package com.izowooi.maplemyth.data

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.emptyPreferences
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.core.stringSetPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.map
import java.io.IOException

enum class FontScalePreference(val multiplier: Float, val label: String) {
    NORMAL(1.0f, "보통"),
    LARGE(1.16f, "크게"),
    EXTRA_LARGE(1.32f, "더 크게"),
}

enum class ContentLevel(val label: String) {
    SIMPLE("쉬운 설명"),
    DETAILED("상세 설명"),
}

enum class ThemePreference(val label: String) {
    SYSTEM("시스템"),
    LIGHT("라이트"),
    DARK("다크"),
}

data class UserSettings(
    val fontScale: FontScalePreference = FontScalePreference.NORMAL,
    val contentLevel: ContentLevel = ContentLevel.SIMPLE,
    val theme: ThemePreference = ThemePreference.SYSTEM,
    val notificationsEnabled: Boolean = false,
    val favoriteIds: Set<String> = emptySet(),
)

private val Context.userPreferencesDataStore: DataStore<Preferences> by preferencesDataStore(
    name = "maple_myth_preferences",
)

class UserPreferencesRepository(context: Context) {
    private val dataStore = context.applicationContext.userPreferencesDataStore

    val settings: Flow<UserSettings> = dataStore.data
        .catch { error ->
            if (error is IOException) emit(emptyPreferences()) else throw error
        }
        .map { preferences ->
            UserSettings(
                fontScale = preferences[FONT_SCALE].toEnumOrDefault(FontScalePreference.NORMAL),
                contentLevel = preferences[CONTENT_LEVEL].toEnumOrDefault(ContentLevel.SIMPLE),
                theme = preferences[THEME].toEnumOrDefault(ThemePreference.SYSTEM),
                notificationsEnabled = preferences[NOTIFICATIONS_ENABLED] ?: false,
                favoriteIds = preferences[FAVORITE_IDS].orEmpty(),
            )
        }

    suspend fun setFontScale(value: FontScalePreference) = update(FONT_SCALE, value.name)

    suspend fun setContentLevel(value: ContentLevel) = update(CONTENT_LEVEL, value.name)

    suspend fun setTheme(value: ThemePreference) = update(THEME, value.name)

    suspend fun setNotificationsEnabled(value: Boolean) = update(NOTIFICATIONS_ENABLED, value)

    suspend fun toggleFavorite(id: String) {
        dataStore.edit { preferences ->
            val current = preferences[FAVORITE_IDS]
                .orEmpty()
                .toMutableSet()
            if (!current.add(id)) current.remove(id)
            preferences[FAVORITE_IDS] = current
        }
    }

    private suspend fun <T> update(key: Preferences.Key<T>, value: T) {
        dataStore.edit { it[key] = value }
    }

    private inline fun <reified T : Enum<T>> String?.toEnumOrDefault(default: T): T {
        return this?.let { value -> enumValues<T>().firstOrNull { it.name == value } } ?: default
    }

    private companion object {
        val FONT_SCALE = stringPreferencesKey("font_scale")
        val CONTENT_LEVEL = stringPreferencesKey("content_level")
        val THEME = stringPreferencesKey("theme")
        val NOTIFICATIONS_ENABLED = booleanPreferencesKey("notifications_enabled")
        val FAVORITE_IDS = stringSetPreferencesKey("favorite_ids")
    }
}
