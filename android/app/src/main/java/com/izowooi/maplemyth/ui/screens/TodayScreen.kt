package com.izowooi.maplemyth.ui.screens

import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.automirrored.rounded.ArrowForward
import androidx.compose.material.icons.rounded.Today
import androidx.compose.material3.Button
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.ElevatedCard
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.izowooi.maplemyth.data.ContentLevel
import com.izowooi.maplemyth.data.model.MythFigure
import com.izowooi.maplemyth.data.model.mythTagLabel
import com.izowooi.maplemyth.ui.components.CategoryPill
import com.izowooi.maplemyth.ui.components.ContentLevelToggle
import com.izowooi.maplemyth.ui.components.FavoriteButton
import com.izowooi.maplemyth.ui.components.MythAssetImage
import java.time.LocalDate
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TodayScreen(
    figure: MythFigure,
    date: LocalDate,
    contentLevel: ContentLevel,
    isFavorite: Boolean,
    onContentLevelChange: (ContentLevel) -> Unit,
    onToggleFavorite: () -> Unit,
    onPreviousDate: () -> Unit,
    onNextDate: () -> Unit,
    onToday: () -> Unit,
    onSelectDate: (LocalDate) -> Unit,
    onOpenDetail: () -> Unit,
    modifier: Modifier = Modifier,
) {
    var showingDatePicker by rememberSaveable { mutableStateOf(false) }
    if (showingDatePicker) {
        val pickerState = androidx.compose.material3.rememberDatePickerState(
            initialSelectedDateMillis = date.atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli(),
        )
        DatePickerDialog(
            onDismissRequest = { showingDatePicker = false },
            confirmButton = {
                TextButton(
                    onClick = {
                        pickerState.selectedDateMillis?.let { millis ->
                            onSelectDate(
                                Instant.ofEpochMilli(millis).atZone(ZoneOffset.UTC).toLocalDate(),
                            )
                        }
                        showingDatePicker = false
                    },
                ) { Text("선택") }
            },
            dismissButton = {
                TextButton(onClick = { showingDatePicker = false }) { Text("취소") }
            },
        ) {
            DatePicker(state = pickerState)
        }
    }

    LazyColumn(
        modifier = modifier,
        contentPadding = androidx.compose.foundation.layout.PaddingValues(
            start = 18.dp,
            end = 18.dp,
            top = 12.dp,
            bottom = 32.dp,
        ),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item {
            DateNavigator(
                date = date,
                onPreviousDate = onPreviousDate,
                onNextDate = onNextDate,
                onToday = onToday,
                onPickDate = { showingDatePicker = true },
            )
        }

        item {
            ElevatedCard(
                modifier = Modifier
                    .fillMaxWidth()
                    .pointerInput(date) {
                        var totalDrag = 0f
                        val threshold = 72.dp.toPx()
                        detectHorizontalDragGestures(
                            onDragStart = { totalDrag = 0f },
                            onHorizontalDrag = { change, amount ->
                                change.consume()
                                totalDrag += amount
                            },
                            onDragEnd = {
                                when {
                                    totalDrag <= -threshold -> onNextDate()
                                    totalDrag >= threshold -> onPreviousDate()
                                }
                            },
                            onDragCancel = { totalDrag = 0f },
                        )
                    },
                shape = RoundedCornerShape(30.dp),
            ) {
                Column {
                    Box {
                        MythAssetImage(
                            assetName = figure.imageAsset,
                            contentDescription = figure.imageAltKo,
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(330.dp),
                        )
                        CategoryPill(
                            category = figure.categoryLabel,
                            modifier = Modifier
                                .align(Alignment.TopStart)
                                .padding(16.dp),
                        )
                        Surface(
                            modifier = Modifier
                                .align(Alignment.TopEnd)
                                .padding(12.dp),
                            color = MaterialTheme.colorScheme.surface.copy(alpha = 0.9f),
                            shape = RoundedCornerShape(50),
                        ) {
                            FavoriteButton(
                                isFavorite = isFavorite,
                                onClick = onToggleFavorite,
                            )
                        }
                    }

                    Column(modifier = Modifier.padding(22.dp)) {
                        Text(
                            text = figure.nameKo,
                            style = MaterialTheme.typography.headlineLarge,
                        )
                        Spacer(Modifier.height(3.dp))
                        Text(
                            text = buildString {
                                append(figure.nameEn)
                                if (figure.romanName.isNotBlank()) append(" · ${figure.romanName}")
                            },
                            style = MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.primary,
                        )
                        Spacer(Modifier.height(13.dp))
                        Text(
                            text = figure.oneLine,
                            style = MaterialTheme.typography.titleLarge,
                            color = MaterialTheme.colorScheme.onSurface,
                        )
                        Spacer(Modifier.height(22.dp))
                        ContentLevelToggle(
                            selected = contentLevel,
                            onSelected = onContentLevelChange,
                        )
                        Spacer(Modifier.height(18.dp))
                        Text(
                            text = if (contentLevel == ContentLevel.SIMPLE) {
                                figure.simpleDescription
                            } else {
                                figure.detailedDescription
                            },
                            style = MaterialTheme.typography.bodyLarge,
                        )
                        Spacer(Modifier.height(20.dp))
                        Button(onClick = onOpenDetail, modifier = Modifier.fillMaxWidth()) {
                            Text("인물 관계와 출처까지 보기")
                        }
                    }
                }
            }
        }

        if (figure.tags.isNotEmpty()) {
            item {
                LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(figure.tags.take(10)) { tag ->
                        Surface(
                            color = MaterialTheme.colorScheme.surfaceVariant,
                            shape = RoundedCornerShape(50),
                        ) {
                            Text(
                                text = "#${tag.mythTagLabel()}",
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 7.dp),
                                style = MaterialTheme.typography.labelLarge,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                }
            }
        }

        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                OutlinedButton(onClick = onPreviousDate, modifier = Modifier.weight(1f)) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = null)
                    Text(" 이전")
                }
                OutlinedButton(onClick = onNextDate, modifier = Modifier.weight(1f)) {
                    Text("다음 ")
                    Icon(Icons.AutoMirrored.Rounded.ArrowForward, contentDescription = null)
                }
            }
        }
    }
}

@Composable
private fun DateNavigator(
    date: LocalDate,
    onPreviousDate: () -> Unit,
    onNextDate: () -> Unit,
    onToday: () -> Unit,
    onPickDate: () -> Unit,
) {
    val formatter = DateTimeFormatter.ofPattern("M월 d일 EEEE", Locale.KOREAN)
    Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
        Surface(
            color = MaterialTheme.colorScheme.surface,
            shape = RoundedCornerShape(22.dp),
            tonalElevation = 1.dp,
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 8.dp, vertical = 7.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                IconButton(onClick = onPreviousDate) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "이전 날짜")
                }
                TextButton(
                    modifier = Modifier.weight(1f),
                    onClick = onPickDate,
                ) {
                    Text(
                        text = date.format(formatter),
                        textAlign = TextAlign.Center,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                    )
                }
                IconButton(onClick = onNextDate) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowForward, contentDescription = "다음 날짜")
                }
                IconButton(onClick = onToday) {
                    Icon(Icons.Rounded.Today, contentDescription = "오늘로 이동")
                }
            }
        }
        if (date.monthValue == 2 && date.dayOfMonth == 29) {
            Text(
                text = "윤년의 오늘은 2월 28일 인물을 다시 만나요.",
                modifier = Modifier.fillMaxWidth(),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center,
            )
        }
    }
}
