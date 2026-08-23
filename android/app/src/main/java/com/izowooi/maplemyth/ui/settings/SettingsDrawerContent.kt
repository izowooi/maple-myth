package com.izowooi.maplemyth.ui.settings

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.AutoStories
import androidx.compose.material.icons.rounded.Notifications
import androidx.compose.material.icons.rounded.Palette
import androidx.compose.material.icons.rounded.TextFields
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalDrawerSheet
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.izowooi.maplemyth.data.ContentLevel
import com.izowooi.maplemyth.data.FontScalePreference
import com.izowooi.maplemyth.data.ThemePreference
import com.izowooi.maplemyth.data.UserSettings

@Composable
fun SettingsDrawerContent(
    settings: UserSettings,
    firebaseConfigured: Boolean,
    onFontScaleChange: (FontScalePreference) -> Unit,
    onContentLevelChange: (ContentLevel) -> Unit,
    onThemeChange: (ThemePreference) -> Unit,
    onNotificationsChange: (Boolean) -> Unit,
    modifier: Modifier = Modifier,
) {
    ModalDrawerSheet(modifier = modifier.fillMaxWidth(0.88f)) {
        Column(
            modifier = Modifier
                .verticalScroll(rememberScrollState())
                .padding(bottom = 32.dp),
        ) {
            Column(modifier = Modifier.padding(horizontal = 22.dp, vertical = 28.dp)) {
                Text(
                    text = "오늘의 신화",
                    style = MaterialTheme.typography.headlineSmall,
                    color = MaterialTheme.colorScheme.primary,
                )
                Spacer(Modifier.height(6.dp))
                Text(
                    text = "읽는 방식은 여기에 조용히 모아두었어요.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }

            HorizontalDivider()

            DrawerSection(
                icon = { Icon(Icons.Rounded.TextFields, contentDescription = null) },
                title = "글자 크기",
                description = "본문과 메뉴 크기를 함께 조절해요.",
            ) {
                ChoiceRow {
                    FontScalePreference.entries.forEach { choice ->
                        FilterChip(
                            selected = settings.fontScale == choice,
                            onClick = { onFontScaleChange(choice) },
                            label = { Text(choice.label) },
                        )
                    }
                }
            }

            DrawerSection(
                icon = { Icon(Icons.Rounded.AutoStories, contentDescription = null) },
                title = "기본 설명",
                description = "아이와 어른에게 맞는 글을 선택해요.",
            ) {
                ChoiceRow {
                    ContentLevel.entries.forEach { choice ->
                        FilterChip(
                            selected = settings.contentLevel == choice,
                            onClick = { onContentLevelChange(choice) },
                            label = { Text(choice.label) },
                        )
                    }
                }
            }

            DrawerSection(
                icon = { Icon(Icons.Rounded.Notifications, contentDescription = null) },
                title = "매일 알림",
                description = if (firebaseConfigured) {
                    "새로운 인물을 만날 시간을 알려드려요."
                } else {
                    "Firebase 설정 파일이 있는 빌드에서 사용할 수 있어요."
                },
                trailing = {
                    Switch(
                        checked = settings.notificationsEnabled,
                        enabled = firebaseConfigured,
                        onCheckedChange = onNotificationsChange,
                    )
                },
            )

            DrawerSection(
                icon = { Icon(Icons.Rounded.Palette, contentDescription = null) },
                title = "테마",
                description = "주변 밝기에 편안한 화면을 골라요.",
            ) {
                ChoiceRow {
                    ThemePreference.entries.forEach { choice ->
                        FilterChip(
                            selected = settings.theme == choice,
                            onClick = { onThemeChange(choice) },
                            label = { Text(choice.label) },
                        )
                    }
                }
            }

            HorizontalDivider(modifier = Modifier.padding(top = 8.dp))
            Text(
                text = "모든 글과 이미지는 앱 안에 저장됩니다.\n오디오·팟캐스트·CDN 연결은 사용하지 않습니다.",
                modifier = Modifier.padding(horizontal = 22.dp, vertical = 20.dp),
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun DrawerSection(
    icon: @Composable () -> Unit,
    title: String,
    description: String,
    trailing: (@Composable () -> Unit)? = null,
    content: @Composable (() -> Unit)? = null,
) {
    Column(modifier = Modifier.padding(horizontal = 22.dp, vertical = 18.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            icon()
            Column(
                modifier = Modifier
                    .weight(1f)
                    .padding(horizontal = 13.dp),
            ) {
                Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(2.dp))
                Text(
                    text = description,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            trailing?.invoke()
        }
        if (content != null) {
            Spacer(Modifier.height(12.dp))
            content()
        }
    }
}

@Composable
private fun ChoiceRow(content: @Composable androidx.compose.foundation.layout.RowScope.() -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        content = content,
    )
}
