package com.izowooi.maplemyth.ui.components

import org.junit.Assert.assertEquals
import org.junit.Assert.assertSame
import org.junit.Test

class AssetImageStateTest {
    @Test
    fun staleStateIsReplacedWithLoadingWhenRequestedAssetChanges() {
        val stale = AssetImageState.Error("zeus.webp")

        assertEquals(
            AssetImageState.Loading("hera.webp"),
            stale.forRequestedAsset("hera.webp"),
        )
    }

    @Test
    fun matchingStateIsKept() {
        val current = AssetImageState.Error("zeus.webp")

        assertSame(current, current.forRequestedAsset("zeus.webp"))
    }
}
