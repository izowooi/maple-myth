package com.izowooi.maplemyth.notifications

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import com.google.android.gms.tasks.Tasks
import com.google.firebase.FirebaseApp
import com.google.firebase.messaging.FirebaseMessaging
import com.izowooi.maplemyth.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

object NotificationCoordinator {
    const val TOPIC = "myth_daily_ko"
    const val CHANNEL_ID = "daily_myth"

    val isFirebaseConfigured: Boolean
        get() = BuildConfig.FIREBASE_CONFIGURED

    suspend fun setTopicEnabled(context: Context, enabled: Boolean): Result<Unit> =
        withContext(Dispatchers.IO) {
            runCatching {
                if (!isFirebaseConfigured) {
                    error("Firebase 설정 파일이 없어 알림을 연결할 수 없습니다.")
                }

                createChannel(context)
                FirebaseApp.getApps(context).firstOrNull()
                    ?: FirebaseApp.initializeApp(context)
                    ?: error("Firebase 초기화에 실패했습니다.")

                val messaging = FirebaseMessaging.getInstance()
                val task = if (enabled) {
                    messaging.subscribeToTopic(TOPIC)
                } else {
                    messaging.unsubscribeFromTopic(TOPIC)
                }
                Tasks.await(task)
                Unit
            }
        }

    fun createChannel(context: Context) {
        val manager = context.getSystemService(NotificationManager::class.java)
        val channel = NotificationChannel(
            CHANNEL_ID,
            "오늘의 신화",
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = "매일 만날 신화 속 인물을 알려드려요."
        }
        manager.createNotificationChannel(channel)
    }
}
