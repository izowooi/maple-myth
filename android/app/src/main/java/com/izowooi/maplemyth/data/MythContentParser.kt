package com.izowooi.maplemyth.data

import com.izowooi.maplemyth.data.model.MythFigure
import org.json.JSONArray
import org.json.JSONException
import org.json.JSONObject

class MythContentFormatException(message: String, cause: Throwable? = null) :
    IllegalArgumentException(message, cause)

object MythContentParser {
    const val SUPPORTED_VERSION = 1

    fun parse(json: String): List<MythFigure> {
        try {
            val root = JSONObject(json)
            if (!root.has("version") || root.isNull("version")) {
                throw MythContentFormatException("최상위 'version'이 필요합니다.")
            }
            val rawVersion = root.opt("version")
            if (rawVersion !is Number || !rawVersion.toDouble().isFinite() || rawVersion.toDouble() % 1.0 != 0.0) {
                throw MythContentFormatException("최상위 'version'은 정수여야 합니다.")
            }
            val version = rawVersion.toInt()
            if (version != SUPPORTED_VERSION) {
                throw MythContentFormatException(
                    "지원하지 않는 콘텐츠 버전입니다: $version (지원: $SUPPORTED_VERSION)",
                )
            }

            val figures = root.optJSONArray("figures")
                ?: throw MythContentFormatException("최상위 'figures' 배열이 필요합니다.")

            return buildList(figures.length()) {
                for (index in 0 until figures.length()) {
                    val item = figures.optJSONObject(index)
                        ?: throw MythContentFormatException("figures[$index]가 JSON object가 아닙니다.")
                    add(parseFigure(item, index))
                }
            }
        } catch (error: MythContentFormatException) {
            throw error
        } catch (error: JSONException) {
            throw MythContentFormatException("신화 콘텐츠 JSON 형식이 올바르지 않습니다.", error)
        }
    }

    private fun parseFigure(item: JSONObject, index: Int): MythFigure {
        val slug = item.firstString("slug", "id")
        val nameKo = item.firstString("nameKo", "name")
        val image = item.optJSONObject("image")
        val wikipedia = item.optJSONObject("wikipedia")

        return MythFigure(
            id = item.firstString("id", "slug"),
            slug = slug,
            dayIndex = item.optInt("dayIndex", -1),
            nameKo = nameKo,
            nameEn = item.firstString("nameEn", "englishName"),
            romanName = item.firstStringOrEmpty("romanName", "romanEquivalent"),
            category = item.firstString("category"),
            oneLine = item.firstString("oneLine", "tagline", "summary"),
            simpleDescription = item.firstString(
                "simpleDescription",
                "easyDescription",
                "simple",
                "easy",
            ),
            detailedDescription = item.firstString(
                "detailedDescription",
                "detailDescription",
                "detailed",
                "detail",
            ),
            imageAsset = item.firstStringOrEmpty("imageAsset", "assetName")
                .ifBlank { image?.firstStringOrEmpty("assetName", "fileName").orEmpty() }
                .ifBlank { "$slug.webp" },
            imageAltKo = item.firstString("imageAltKo", "imageAlt"),
            aliases = item.stringList("aliases"),
            tags = item.stringList("tags"),
            sourceUrl = item.firstStringOrEmpty("sourceUrl")
                .ifBlank { wikipedia?.firstStringOrEmpty("url", "sourceUrl").orEmpty() },
            imageSourceUrl = item.firstStringOrEmpty("imageSourceUrl")
                .ifBlank { image?.firstStringOrEmpty("sourceUrl", "url").orEmpty() },
            imageAttribution = item.firstStringOrEmpty("imageAttribution")
                .ifBlank { image?.firstStringOrEmpty("attribution", "author").orEmpty() },
            imageLicense = item.firstStringOrEmpty("imageLicense")
                .ifBlank { image?.firstStringOrEmpty("license", "licenseName").orEmpty() },
            imageLicenseUrl = item.firstStringOrEmpty("imageLicenseUrl")
                .ifBlank { image?.firstStringOrEmpty("licenseUrl").orEmpty() },
            imageModification = item.firstString("imageModification"),
        ).also { figure ->
            if (figure.id.isBlank()) {
                throw MythContentFormatException("figures[$index]의 id/slug가 비어 있습니다.")
            }
        }
    }

    private fun JSONObject.firstString(vararg keys: String): String {
        return firstStringOrEmpty(*keys).ifBlank {
            throw MythContentFormatException("필수 문자열이 없습니다: ${keys.joinToString(" 또는 ")}")
        }
    }

    private fun JSONObject.firstStringOrEmpty(vararg keys: String): String {
        for (key in keys) {
            if (!has(key) || isNull(key)) continue
            val value = opt(key)
            if (value is String && value.isNotBlank()) return value.trim()
        }
        return ""
    }

    private fun JSONObject.stringList(key: String): List<String> {
        val array = optJSONArray(key) ?: return emptyList()
        return array.toStringList()
    }

    private fun JSONArray.toStringList(): List<String> = buildList(length()) {
        for (index in 0 until length()) {
            val value = optString(index).trim()
            if (value.isNotEmpty()) add(value)
        }
    }
}
