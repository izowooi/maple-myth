package com.izowooi.maplemyth.data

import java.time.LocalDate
import java.time.Month

/** Maps every calendar date onto the stable 365-day content calendar. */
object MythDayMapper {
    const val DAYS_IN_CONTENT_YEAR = 365
    const val FEBRUARY_28_INDEX = 59

    fun dayIndexFor(date: LocalDate): Int {
        if (date.month == Month.FEBRUARY && date.dayOfMonth == 29) {
            return FEBRUARY_28_INDEX
        }

        val leapAdjustment = if (date.isLeapYear && date.monthValue > Month.FEBRUARY.value) 1 else 0
        return date.dayOfYear - leapAdjustment
    }
}
