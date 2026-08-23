package com.izowooi.maplemyth.ui.components

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ImageNotSupported
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.IntSize
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

internal sealed interface AssetImageState {
    val assetName: String

    data class Loading(override val assetName: String) : AssetImageState
    data class Ready(
        override val assetName: String,
        val bitmap: ImageBitmap,
    ) : AssetImageState
    data class Error(override val assetName: String) : AssetImageState
}

internal fun AssetImageState.forRequestedAsset(requestedAssetName: String): AssetImageState =
    if (assetName == requestedAssetName) this else AssetImageState.Loading(requestedAssetName)

@Composable
fun MythAssetImage(
    assetName: String,
    contentDescription: String,
    modifier: Modifier = Modifier,
    contentScale: ContentScale = ContentScale.Crop,
) {
    val assetManager = LocalContext.current.assets
    var measuredSize by remember(assetName) { mutableStateOf(IntSize.Zero) }
    val targetWidth = measuredSize.width.toDecodeBucket()
    val targetHeight = measuredSize.height.toDecodeBucket()
    val state by produceState<AssetImageState>(
        initialValue = AssetImageState.Loading(assetName),
        assetName,
        targetWidth,
        targetHeight,
    ) {
        value = AssetImageState.Loading(assetName)
        if (targetWidth == 0 || targetHeight == 0) return@produceState
        value = withContext(Dispatchers.IO) {
            try {
                val path = "images/$assetName"
                val cacheKey = "$assetName@$targetWidth×$targetHeight"
                MythBitmapCache.images.get(cacheKey)?.let { cached ->
                    return@withContext AssetImageState.Ready(assetName, cached.asImageBitmap())
                }
                val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                assetManager.open(path).use { BitmapFactory.decodeStream(it, null, bounds) }
                val decodeOptions = BitmapFactory.Options().apply {
                    inSampleSize = calculateSampleSize(
                        width = bounds.outWidth,
                        height = bounds.outHeight,
                        targetWidth = targetWidth,
                        targetHeight = targetHeight,
                    )
                }
                val bitmap = assetManager.open(path).use { stream ->
                    BitmapFactory.decodeStream(stream, null, decodeOptions)
                } ?: error("이미지를 decode할 수 없습니다: $path")
                MythBitmapCache.images.put(cacheKey, bitmap)
                AssetImageState.Ready(assetName, bitmap.asImageBitmap())
            } catch (error: CancellationException) {
                throw error
            } catch (_: Exception) {
                AssetImageState.Error(assetName)
            }
        }
    }

    Box(
        modifier = modifier
            .onSizeChanged { measuredSize = it }
            .background(MaterialTheme.colorScheme.surfaceVariant),
        contentAlignment = Alignment.Center,
    ) {
        when (val current = state.forRequestedAsset(assetName)) {
            is AssetImageState.Loading -> CircularProgressIndicator(
                modifier = Modifier.fillMaxSize(0.12f),
                strokeWidth = 2.dp,
            )

            is AssetImageState.Ready -> Image(
                bitmap = current.bitmap,
                contentDescription = contentDescription,
                modifier = Modifier.fillMaxSize(),
                contentScale = contentScale,
            )

            is AssetImageState.Error -> Icon(
                imageVector = Icons.Rounded.ImageNotSupported,
                contentDescription = "이미지를 열 수 없음",
                tint = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.fillMaxSize(0.18f),
            )
        }
    }
}

private fun calculateSampleSize(
    width: Int,
    height: Int,
    targetWidth: Int,
    targetHeight: Int,
): Int {
    if (width <= 0 || height <= 0 || targetWidth <= 0 || targetHeight <= 0) return 1
    var sampleSize = 1
    while (
        width / (sampleSize * 2) >= targetWidth &&
        height / (sampleSize * 2) >= targetHeight
    ) {
        sampleSize *= 2
    }
    return sampleSize
}

private fun Int.toDecodeBucket(): Int {
    if (this <= 0) return 0
    val bucketSize = 128
    return ((this + bucketSize - 1) / bucketSize) * bucketSize
}

private object MythBitmapCache {
    private val maxSizeKiB = (Runtime.getRuntime().maxMemory() / 1_024L / 16L)
        .coerceIn(8L * 1_024L, 32L * 1_024L)
        .toInt()

    val images = object : LruCache<String, Bitmap>(maxSizeKiB) {
        override fun sizeOf(key: String, value: Bitmap): Int {
            return (value.allocationByteCount / 1_024).coerceAtLeast(1)
        }
    }
}
