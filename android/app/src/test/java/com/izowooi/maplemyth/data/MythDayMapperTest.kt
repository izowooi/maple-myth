package com.izowooi.maplemyth.data

import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate

class MythDayMapperTest {
    @Test
    fun nonLeapYear_mapsEveryDateToUniqueDay() {
        val firstDay = LocalDate.of(2025, 1, 1)
        val mapped = (0 until 365).map { MythDayMapper.dayIndexFor(firstDay.plusDays(it.toLong())) }

        assertEquals((1..365).toList(), mapped)
    }

    @Test
    fun leapDay_repeatsFebruary28_andKeepsOtherMappingsStable() {
        val firstDay = LocalDate.of(2024, 1, 1)
        val mapped = (0 until 366).map { MythDayMapper.dayIndexFor(firstDay.plusDays(it.toLong())) }
        val counts = mapped.groupingBy { it }.eachCount()

        assertEquals((1..365).toSet(), mapped.toSet())
        assertEquals(2, counts[MythDayMapper.FEBRUARY_28_INDEX])
        assertEquals(1, counts[60])
        assertEquals(59, MythDayMapper.dayIndexFor(LocalDate.of(2024, 2, 28)))
        assertEquals(59, MythDayMapper.dayIndexFor(LocalDate.of(2024, 2, 29)))
        assertEquals(60, MythDayMapper.dayIndexFor(LocalDate.of(2024, 3, 1)))
    }
}
