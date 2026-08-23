package com.izowooi.maplemyth.data

import android.content.Context
import com.izowooi.maplemyth.data.model.MythFigure
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.FileNotFoundException
import java.io.IOException

sealed interface MythContentResult {
    data class Ready(val figures: List<MythFigure>) : MythContentResult

    data class Error(
        val title: String,
        val detail: String,
    ) : MythContentResult
}

interface MythRepository {
    suspend fun load(): MythContentResult
}

class AssetMythRepository(context: Context) : MythRepository {
    private val assets = context.applicationContext.assets

    override suspend fun load(): MythContentResult = withContext(Dispatchers.IO) {
        try {
            val json = assets.open(CONTENT_PATH).bufferedReader().use { it.readText() }
            val figures = MythContentParser.parse(json)
            val availableImages = assets.list(IMAGE_DIRECTORY)?.toSet().orEmpty()
            val validationErrors = MythContentValidator.validate(figures, availableImages)
            if (validationErrors.isNotEmpty()) {
                MythContentResult.Error(
                    title = "콘텐츠를 확인할 수 없어요",
                    detail = validationErrors.take(MAX_REPORTED_ERRORS).joinToString("\n• ", prefix = "• ") +
                        if (validationErrors.size > MAX_REPORTED_ERRORS) {
                            "\n외 ${validationErrors.size - MAX_REPORTED_ERRORS}개 오류"
                        } else {
                            ""
                        },
                )
            } else {
                MythContentResult.Ready(figures.sortedBy { it.dayIndex })
            }
        } catch (_: FileNotFoundException) {
            MythContentResult.Error(
                title = "신화 콘텐츠가 아직 준비되지 않았어요",
                detail = "앱 번들에 $CONTENT_PATH 파일을 추가해 주세요. 가짜 콘텐츠는 표시하지 않습니다.",
            )
        } catch (error: MythContentFormatException) {
            MythContentResult.Error(
                title = "콘텐츠 형식이 올바르지 않아요",
                detail = error.message ?: "JSON 계약을 확인해 주세요.",
            )
        } catch (error: IOException) {
            MythContentResult.Error(
                title = "콘텐츠를 읽지 못했어요",
                detail = error.localizedMessage ?: "앱 번들을 확인해 주세요.",
            )
        }
    }

    companion object {
        const val CONTENT_PATH = "content/myth_figures.json"
        const val IMAGE_DIRECTORY = "images"
        private const val MAX_REPORTED_ERRORS = 12
    }
}
