package com.izowooi.maplemyth

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithContentDescription
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.test.espresso.Espresso.pressBack
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class MapleMythJourneyTest {
    @get:Rule
    val composeRule = createAndroidComposeRule<MainActivity>()

    @Test
    fun dailySettingsSearchAndFavoriteJourney() {
        composeRule.waitUntil(timeoutMillis = 20_000) {
            composeRule.onAllNodesWithContentDescription("즐겨찾기 추가")
                .fetchSemanticsNodes().isNotEmpty() ||
                composeRule.onAllNodesWithContentDescription("즐겨찾기 해제")
                    .fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("오늘의 신화").assertIsDisplayed()
        composeRule.onNodeWithText("상세 설명").performClick()

        composeRule.onNodeWithContentDescription("설정 열기").performClick()
        composeRule.onNodeWithText("글자 크기").assertIsDisplayed()
        composeRule.onNodeWithText("기본 설명").assertIsDisplayed()
        pressBack()

        composeRule.onNodeWithText("탐색").performClick()
        composeRule.onNodeWithText("신화 속 인물 찾기").assertIsDisplayed()
        composeRule.onNode(hasSetTextAction()).performTextInput("아킬레우스")
        composeRule.waitUntil(timeoutMillis = 10_000) {
            composeRule.onAllNodesWithText("아킬레우스").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onAllNodesWithText("아킬레우스").onFirst().performClick()

        val addButtons = composeRule.onAllNodesWithContentDescription("즐겨찾기 추가")
        if (addButtons.fetchSemanticsNodes().isNotEmpty()) {
            addButtons.onFirst().performClick()
        }
        composeRule.onNodeWithContentDescription("뒤로").performClick()
        composeRule.onNodeWithText("즐겨찾기").performClick()
        composeRule.waitUntil(timeoutMillis = 10_000) {
            composeRule.onAllNodesWithText("아킬레우스").fetchSemanticsNodes().isNotEmpty()
        }
        composeRule.onNodeWithText("아킬레우스").assertIsDisplayed()
    }
}
