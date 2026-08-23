package com.izowooi.maplemyth.notifications

import android.Manifest
import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Intent
import android.content.pm.PackageManager
import com.google.firebase.messaging.FirebaseMessaging
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import com.izowooi.maplemyth.MainActivity
import com.izowooi.maplemyth.R
import com.izowooi.maplemyth.data.UserPreferencesRepository
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking

@SuppressLint("MissingFirebaseInstanceTokenRefresh")
class MythFirebaseMessagingService : FirebaseMessagingService() {
    override fun onRegistered(installationId: String) {
        super.onRegistered(installationId)
        // FCM 25.1부터 onNewToken 대신 전달되는 installation ID는 기록하거나 외부로
        // 전달하지 않는다. 사용자가 알림을 켠 경우에만 일일 신화 topic을 복원한다.
        val shouldSubscribe = isLocallyOptedIn()
        if (shouldSubscribe && NotificationCoordinator.isFirebaseConfigured) {
            FirebaseMessaging.getInstance().subscribeToTopic(NotificationCoordinator.TOPIC)
        }
    }

    override fun onMessageReceived(message: RemoteMessage) {
        if (
            !NotificationCoordinator.isFirebaseConfigured ||
            !isLocallyOptedIn() ||
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            return
        }

        NotificationCoordinator.createChannel(this)
        val openAppIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
        }
        val pendingIntent = PendingIntent.getActivity(
            this,
            0,
            openAppIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val notification = Notification.Builder(this, NotificationCoordinator.CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_stat_myth)
            .setContentTitle(message.notification?.title ?: "오늘의 신화")
            .setContentText(message.notification?.body ?: "오늘 만날 신화 속 인물을 확인해 보세요.")
            .setStyle(
                Notification.BigTextStyle().bigText(
                    message.notification?.body ?: "오늘 만날 신화 속 인물을 확인해 보세요.",
                ),
            )
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)
            .build()

        getSystemService(NotificationManager::class.java).notify(message.messageId?.hashCode() ?: 1001, notification)
    }

    private fun isLocallyOptedIn(): Boolean = runBlocking(Dispatchers.IO) {
        UserPreferencesRepository(applicationContext).settings.first().notificationsEnabled
    }
}
