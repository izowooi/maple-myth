package com.izowooi.maplemyth.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Clear
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.izowooi.maplemyth.data.MythSearch
import com.izowooi.maplemyth.data.model.MythFigure
import com.izowooi.maplemyth.data.model.mythTagLabel
import com.izowooi.maplemyth.ui.components.MythListRow

@Composable
fun ExploreScreen(
    figures: List<MythFigure>,
    favoriteIds: Set<String>,
    query: String,
    category: String,
    tag: String,
    onQueryChange: (String) -> Unit,
    onCategoryChange: (String) -> Unit,
    onTagChange: (String) -> Unit,
    onOpenFigure: (String) -> Unit,
    onToggleFavorite: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val categories = remember(figures) { MythSearch.categories(figures) }
    val tags = remember(figures) { MythSearch.tags(figures) }
    val filtered = remember(figures, query, category, tag) {
        MythSearch.filter(figures, query, category, tag)
    }

    Column(
        modifier = modifier
            .fillMaxSize()
            .padding(top = 10.dp),
    ) {
        Column(modifier = Modifier.padding(horizontal = 18.dp)) {
            Text(
                text = "신화 속 인물 찾기",
                style = MaterialTheme.typography.headlineSmall,
            )
            Spacer(Modifier.height(5.dp))
            Text(
                text = "이름, 별칭, 이야기로 365명의 인물을 탐색해 보세요.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(Modifier.height(15.dp))
            OutlinedTextField(
                value = query,
                onValueChange = onQueryChange,
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                shape = androidx.compose.foundation.shape.RoundedCornerShape(18.dp),
                label = { Text("이름·별칭·키워드 검색") },
                leadingIcon = { Icon(Icons.Rounded.Search, contentDescription = null) },
                trailingIcon = {
                    if (query.isNotEmpty()) {
                        IconButton(onClick = { onQueryChange("") }) {
                            Icon(Icons.Rounded.Clear, contentDescription = "검색어 지우기")
                        }
                    }
                },
            )
        }

        Spacer(Modifier.height(12.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            items(categories) { item ->
                FilterChip(
                    selected = category == item,
                    onClick = { onCategoryChange(item) },
                    label = {
                        Text(
                            if (item == MythSearch.ALL_CATEGORIES) {
                                item
                            } else {
                                figures.firstOrNull { it.category == item }?.categoryLabel ?: item
                            },
                        )
                    },
                )
            }
        }

        Text(
            text = "이야기",
            modifier = Modifier.padding(start = 20.dp, top = 9.dp, bottom = 2.dp),
            style = MaterialTheme.typography.labelLarge,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        LazyRow(
            contentPadding = PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            items(tags) { item ->
                FilterChip(
                    selected = tag == item,
                    onClick = { onTagChange(item) },
                    label = {
                        Text(
                            if (item == MythSearch.ALL_TAGS) "전체" else item.mythTagLabel(),
                        )
                    },
                )
            }
        }

        Text(
            text = "${filtered.size}명",
            modifier = Modifier.padding(horizontal = 20.dp, vertical = 9.dp),
            style = MaterialTheme.typography.labelLarge,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )

        if (filtered.isEmpty()) {
            EmptySearchState(modifier = Modifier.weight(1f))
        } else {
            LazyColumn(
                modifier = Modifier.weight(1f),
                contentPadding = PaddingValues(start = 18.dp, end = 18.dp, bottom = 28.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                items(filtered, key = { it.id }) { figure ->
                    MythListRow(
                        figure = figure,
                        isFavorite = figure.id in favoriteIds,
                        onClick = { onOpenFigure(figure.id) },
                        onToggleFavorite = { onToggleFavorite(figure.id) },
                    )
                }
            }
        }
    }
}

@Composable
private fun EmptySearchState(modifier: Modifier = Modifier) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .padding(32.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text(
            text = "찾는 인물이 없어요",
            modifier = Modifier.fillMaxWidth(),
            style = MaterialTheme.typography.titleLarge,
            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
        )
        Spacer(Modifier.height(8.dp))
        Text(
            text = "다른 이름이나 이야기 키워드로 검색해 보세요.",
            modifier = Modifier.fillMaxWidth(),
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = androidx.compose.ui.text.style.TextAlign.Center,
        )
    }
}
