package com.izowooi.maplemyth.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.OpenInNew
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.izowooi.maplemyth.data.ContentLevel
import com.izowooi.maplemyth.data.model.MythFigure
import com.izowooi.maplemyth.data.model.mythTagLabel
import com.izowooi.maplemyth.ui.components.CategoryPill
import com.izowooi.maplemyth.ui.components.ContentLevelToggle
import com.izowooi.maplemyth.ui.components.FavoriteButton
import com.izowooi.maplemyth.ui.components.MythAssetImage

@Composable
fun DetailScreen(
    figure: MythFigure,
    contentLevel: ContentLevel,
    isFavorite: Boolean,
    onContentLevelChange: (ContentLevel) -> Unit,
    onToggleFavorite: () -> Unit,
    modifier: Modifier = Modifier,
) {
    LazyColumn(
        modifier = modifier,
        contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 40.dp),
    ) {
        item {
            Box {
                MythAssetImage(
                    assetName = figure.imageAsset,
                    contentDescription = figure.imageAltKo,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(390.dp),
                )
                CategoryPill(
                    category = figure.categoryLabel,
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .padding(20.dp),
                )
                Surface(
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(14.dp),
                    color = MaterialTheme.colorScheme.surface.copy(alpha = 0.92f),
                    shape = RoundedCornerShape(50),
                ) {
                    FavoriteButton(isFavorite = isFavorite, onClick = onToggleFavorite)
                }
            }
        }

        item {
            Column(modifier = Modifier.padding(horizontal = 22.dp, vertical = 24.dp)) {
                Text(figure.nameKo, style = MaterialTheme.typography.displaySmall)
                Spacer(Modifier.height(4.dp))
                Text(
                    text = buildString {
                        append(figure.nameEn)
                        if (figure.romanName.isNotBlank()) append(" · ${figure.romanName}")
                    },
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.primary,
                )
                if (figure.aliases.isNotEmpty()) {
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = "다른 이름  ${figure.aliases.joinToString(" · ")}",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Spacer(Modifier.height(18.dp))
                Text(
                    text = figure.oneLine,
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.Bold,
                )
                Spacer(Modifier.height(24.dp))
                ContentLevelToggle(selected = contentLevel, onSelected = onContentLevelChange)
                Spacer(Modifier.height(20.dp))
                Text(
                    text = if (contentLevel == ContentLevel.SIMPLE) {
                        figure.simpleDescription
                    } else {
                        figure.detailedDescription
                    },
                    style = MaterialTheme.typography.bodyLarge,
                )
            }
        }

        if (figure.tags.isNotEmpty()) {
            item {
                Text(
                    text = "이 인물의 이야기",
                    modifier = Modifier.padding(horizontal = 22.dp),
                    style = MaterialTheme.typography.titleMedium,
                )
                Spacer(Modifier.height(10.dp))
                LazyRow(
                    contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 22.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(figure.tags) { tag ->
                        Surface(
                            shape = RoundedCornerShape(50),
                            color = MaterialTheme.colorScheme.primaryContainer,
                        ) {
                            Text(
                                text = tag.mythTagLabel(),
                                modifier = Modifier.padding(horizontal = 13.dp, vertical = 8.dp),
                                style = MaterialTheme.typography.labelLarge,
                            )
                        }
                    }
                }
                Spacer(Modifier.height(26.dp))
            }
        }

        item {
            HorizontalDivider(modifier = Modifier.padding(horizontal = 22.dp))
            Column(modifier = Modifier.padding(horizontal = 22.dp, vertical = 20.dp)) {
                Text("자료와 이미지", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(8.dp))
                if (figure.imageAttribution.isNotBlank()) {
                    Text(
                        text = "이미지: ${figure.imageAttribution}",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                if (figure.imageLicense.isNotBlank()) {
                    Text(
                        text = "권리·이용 정보: ${figure.imageLicense}",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Text(
                    text = "변경 사항: ${figure.imageModification}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Spacer(Modifier.height(7.dp))
                SourceLink(label = "인물 출처", url = figure.sourceUrl)
                SourceLink(label = "이미지 출처·생성 정보", url = figure.imageSourceUrl)
                SourceLink(label = "라이선스·이용 조건", url = figure.imageLicenseUrl)
            }
        }
    }
}

@Composable
private fun SourceLink(label: String, url: String) {
    if (!url.startsWith("https://")) return
    val uriHandler = LocalUriHandler.current
    TextButton(onClick = { runCatching { uriHandler.openUri(url) } }) {
        Text(label)
        Icon(
            imageVector = Icons.AutoMirrored.Rounded.OpenInNew,
            contentDescription = "외부 링크",
            modifier = Modifier.padding(start = 6.dp),
        )
    }
}
