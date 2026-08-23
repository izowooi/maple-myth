package com.izowooi.maplemyth.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import com.izowooi.maplemyth.data.ThemePreference

private val LightColorScheme = lightColorScheme(
    primary = Aegean,
    onPrimary = Paper,
    primaryContainer = AegeanSoft,
    onPrimaryContainer = Ink,
    secondary = Terracotta,
    tertiary = Laurel,
    background = Ivory,
    onBackground = Ink,
    surface = Paper,
    onSurface = Ink,
    surfaceVariant = Color(0xFFF0EEE8),
    onSurfaceVariant = InkSoft,
    outline = Color(0xFFBBC1C8),
)

private val DarkColorScheme = darkColorScheme(
    primary = Sky,
    onPrimary = Color(0xFF062B68),
    primaryContainer = Color(0xFF193D7A),
    onPrimaryContainer = Moon,
    secondary = Ember,
    tertiary = Color(0xFF8DD5B4),
    background = Night,
    onBackground = Moon,
    surface = NightSurface,
    onSurface = Moon,
    surfaceVariant = NightSurfaceRaised,
    onSurfaceVariant = Color(0xFFC6CBD2),
    outline = Color(0xFF8D939B),
)

@Composable
fun MapleMythTheme(
    themePreference: ThemePreference = ThemePreference.SYSTEM,
    content: @Composable () -> Unit,
) {
    val useDarkTheme = when (themePreference) {
        ThemePreference.SYSTEM -> isSystemInDarkTheme()
        ThemePreference.LIGHT -> false
        ThemePreference.DARK -> true
    }

    MaterialTheme(
        colorScheme = if (useDarkTheme) DarkColorScheme else LightColorScheme,
        typography = MapleTypography,
        content = content,
    )
}
