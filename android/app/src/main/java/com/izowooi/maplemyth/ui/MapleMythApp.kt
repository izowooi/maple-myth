package com.izowooi.maplemyth.ui

import android.Manifest
import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.BackHandler
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.AutoStories
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material.icons.rounded.Menu
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalNavigationDrawer
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.rememberDrawerState
import androidx.compose.material3.DrawerValue
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import com.izowooi.maplemyth.data.AssetMythRepository
import com.izowooi.maplemyth.data.ContentLevel
import com.izowooi.maplemyth.data.MythContentResult
import com.izowooi.maplemyth.data.MythDayMapper
import com.izowooi.maplemyth.data.MythRepository
import com.izowooi.maplemyth.data.MythSearch
import com.izowooi.maplemyth.data.UserPreferencesRepository
import com.izowooi.maplemyth.data.UserSettings
import com.izowooi.maplemyth.data.ThemePreference
import com.izowooi.maplemyth.data.model.MythFigure
import com.izowooi.maplemyth.notifications.NotificationCoordinator
import com.izowooi.maplemyth.ui.screens.DetailScreen
import com.izowooi.maplemyth.ui.screens.ExploreScreen
import com.izowooi.maplemyth.ui.screens.FavoritesScreen
import com.izowooi.maplemyth.ui.screens.TodayScreen
import com.izowooi.maplemyth.ui.settings.SettingsDrawerContent
import com.izowooi.maplemyth.ui.theme.MapleMythTheme
import kotlinx.coroutines.launch
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.core.view.WindowCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import java.time.LocalDate

private enum class MainDestination(val label: String) {
    TODAY("오늘"),
    EXPLORE("탐색"),
    FAVORITES("즐겨찾기"),
}

@Composable
fun MapleMythRoot() {
    val context = LocalContext.current
    val preferences = remember(context) { UserPreferencesRepository(context) }
    val repository = remember(context) { AssetMythRepository(context) }
    val settings by preferences.settings.collectAsState(initial = UserSettings())
    val systemDark = isSystemInDarkTheme()
    val useDarkTheme = when (settings.theme) {
        ThemePreference.SYSTEM -> systemDark
        ThemePreference.LIGHT -> false
        ThemePreference.DARK -> true
    }
    val view = LocalView.current

    SideEffect {
        val window = (view.context as? Activity)?.window ?: return@SideEffect
        WindowCompat.getInsetsController(window, view).apply {
            isAppearanceLightStatusBars = !useDarkTheme
            isAppearanceLightNavigationBars = !useDarkTheme
        }
    }

    MapleMythTheme(themePreference = settings.theme) {
        val systemDensity = LocalDensity.current
        CompositionLocalProvider(
            LocalDensity provides Density(
                density = systemDensity.density,
                fontScale = systemDensity.fontScale * settings.fontScale.multiplier,
            ),
        ) {
            MapleMythApp(
                repository = repository,
                preferences = preferences,
                settings = settings,
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MapleMythApp(
    repository: MythRepository,
    preferences: UserPreferencesRepository,
    settings: UserSettings,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val drawerState = rememberDrawerState(initialValue = DrawerValue.Closed)
    val snackbarHostState = remember { SnackbarHostState() }
    var reloadToken by remember { mutableIntStateOf(0) }
    var selectedDateText by rememberSaveable { mutableStateOf(LocalDate.now().toString()) }
    var followsToday by rememberSaveable { mutableStateOf(true) }
    var destinationName by rememberSaveable { mutableStateOf(MainDestination.TODAY.name) }
    var detailFigureId by rememberSaveable { mutableStateOf<String?>(null) }
    var exploreQuery by rememberSaveable { mutableStateOf("") }
    var exploreCategory by rememberSaveable { mutableStateOf(MythSearch.ALL_CATEGORIES) }
    var exploreTag by rememberSaveable { mutableStateOf(MythSearch.ALL_TAGS) }

    BackHandler(enabled = detailFigureId != null) {
        detailFigureId = null
    }

    val selectedDate = remember(selectedDateText) { LocalDate.parse(selectedDateText) }
    val lifecycleOwner = LocalLifecycleOwner.current

    DisposableEffect(lifecycleOwner, context, followsToday) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME && followsToday) {
                selectedDateText = LocalDate.now().toString()
            }
        }
        val clockReceiver = object : BroadcastReceiver() {
            override fun onReceive(receiverContext: Context?, intent: Intent?) {
                if (followsToday) selectedDateText = LocalDate.now().toString()
            }
        }
        val clockChanges = IntentFilter().apply {
            addAction(Intent.ACTION_DATE_CHANGED)
            addAction(Intent.ACTION_TIME_CHANGED)
            addAction(Intent.ACTION_TIMEZONE_CHANGED)
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        context.registerReceiver(clockReceiver, clockChanges, Context.RECEIVER_NOT_EXPORTED)
        onDispose {
            lifecycleOwner.lifecycle.removeObserver(observer)
            context.unregisterReceiver(clockReceiver)
        }
    }
    val destination = remember(destinationName) {
        MainDestination.entries.firstOrNull { it.name == destinationName } ?: MainDestination.TODAY
    }
    val contentResult by produceState<MythContentResult?>(null, repository, reloadToken) {
        value = repository.load()
    }

    val applyNotifications: (Boolean) -> Unit = { enabled ->
        scope.launch {
            val result = NotificationCoordinator.setTopicEnabled(context, enabled)
            if (result.isSuccess) {
                preferences.setNotificationsEnabled(enabled)
                snackbarHostState.showSnackbar(
                    if (enabled) "매일 신화 알림을 켰어요." else "신화 알림을 껐어요.",
                )
            } else {
                snackbarHostState.showSnackbar(
                    result.exceptionOrNull()?.localizedMessage ?: "알림 설정을 바꾸지 못했어요.",
                )
            }
        }
    }
    val notificationPermissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission(),
    ) { granted ->
        if (granted) {
            applyNotifications(true)
        } else {
            scope.launch { snackbarHostState.showSnackbar("알림 권한이 필요합니다.") }
        }
    }

    LaunchedEffect(settings.notificationsEnabled, NotificationCoordinator.isFirebaseConfigured) {
        if (settings.notificationsEnabled && !NotificationCoordinator.isFirebaseConfigured) {
            snackbarHostState.showSnackbar(
                "이 빌드에는 Firebase 설정이 없어 기존 알림 선택만 유지했어요.",
            )
        } else if (settings.notificationsEnabled) {
            if (
                context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) ==
                PackageManager.PERMISSION_GRANTED
            ) {
                val result = NotificationCoordinator.setTopicEnabled(context, true)
                if (result.isFailure) {
                    snackbarHostState.showSnackbar("알림 구독을 다시 확인해 주세요.")
                }
            } else {
                val result = NotificationCoordinator.setTopicEnabled(context, false)
                if (result.isSuccess) {
                    preferences.setNotificationsEnabled(false)
                    snackbarHostState.showSnackbar("알림 권한이 꺼져 신화 알림도 껐어요.")
                } else {
                    snackbarHostState.showSnackbar(
                        "알림 권한이 꺼져 있지만 구독을 해제하지 못했어요.",
                    )
                }
            }
        }
    }

    ModalNavigationDrawer(
        drawerState = drawerState,
        drawerContent = {
            SettingsDrawerContent(
                settings = settings,
                firebaseConfigured = NotificationCoordinator.isFirebaseConfigured,
                onFontScaleChange = { value -> scope.launch { preferences.setFontScale(value) } },
                onContentLevelChange = { value -> scope.launch { preferences.setContentLevel(value) } },
                onThemeChange = { value -> scope.launch { preferences.setTheme(value) } },
                onNotificationsChange = { enabled ->
                    if (!enabled) {
                        applyNotifications(false)
                    } else if (!NotificationCoordinator.isFirebaseConfigured) {
                        scope.launch { snackbarHostState.showSnackbar("이 빌드에는 Firebase 설정이 없습니다.") }
                    } else if (
                        context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) ==
                        PackageManager.PERMISSION_GRANTED
                    ) {
                        applyNotifications(true)
                    } else {
                        notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                    }
                },
            )
        },
    ) {
        Scaffold(
            containerColor = MaterialTheme.colorScheme.background,
            snackbarHost = { SnackbarHost(snackbarHostState) },
            topBar = {
                TopAppBar(
                    title = {
                        Text(
                            text = if (detailFigureId != null) {
                                (contentResult as? MythContentResult.Ready)
                                    ?.figures
                                    ?.firstOrNull { it.id == detailFigureId }
                                    ?.nameKo
                                    ?: "인물 이야기"
                            } else if (destination == MainDestination.TODAY) {
                                "오늘의 신화"
                            } else {
                                destination.label
                            },
                        )
                    },
                    navigationIcon = {
                        IconButton(
                            onClick = {
                                if (detailFigureId != null) {
                                    detailFigureId = null
                                } else {
                                    scope.launch { drawerState.open() }
                                }
                            },
                        ) {
                            Icon(
                                imageVector = if (detailFigureId != null) {
                                    Icons.AutoMirrored.Rounded.ArrowBack
                                } else {
                                    Icons.Rounded.Menu
                                },
                                contentDescription = if (detailFigureId != null) "뒤로" else "설정 열기",
                            )
                        }
                    },
                    colors = TopAppBarDefaults.topAppBarColors(
                        containerColor = MaterialTheme.colorScheme.background,
                    ),
                )
            },
            bottomBar = {
                if (detailFigureId == null) {
                    NavigationBar {
                        MainDestination.entries.forEach { item ->
                            NavigationBarItem(
                                selected = destination == item,
                                onClick = {
                                    destinationName = item.name
                                    detailFigureId = null
                                },
                                icon = {
                                    Icon(
                                        imageVector = when (item) {
                                            MainDestination.TODAY -> Icons.Rounded.AutoStories
                                            MainDestination.EXPLORE -> Icons.Rounded.Search
                                            MainDestination.FAVORITES -> Icons.Rounded.Favorite
                                        },
                                        contentDescription = null,
                                    )
                                },
                                label = { Text(item.label) },
                            )
                        }
                    }
                }
            },
        ) { innerPadding ->
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding),
            ) {
                when (val result = contentResult) {
                    null -> LoadingContent()
                    is MythContentResult.Error -> ContentError(
                        error = result,
                        onRetry = { reloadToken++ },
                    )
                    is MythContentResult.Ready -> ReadyContent(
                        figures = result.figures,
                        selectedDate = selectedDate,
                        destination = destination,
                        detailFigureId = detailFigureId,
                        settings = settings,
                        onSelectDate = { date ->
                            selectedDateText = date.toString()
                            followsToday = date == LocalDate.now()
                        },
                        onOpenFigure = { detailFigureId = it },
                        onCloseDetail = { detailFigureId = null },
                        onToggleFavorite = { id -> scope.launch { preferences.toggleFavorite(id) } },
                        onContentLevelChange = { level ->
                            scope.launch { preferences.setContentLevel(level) }
                        },
                        exploreQuery = exploreQuery,
                        exploreCategory = exploreCategory,
                        exploreTag = exploreTag,
                        onExploreQueryChange = { exploreQuery = it },
                        onExploreCategoryChange = { exploreCategory = it },
                        onExploreTagChange = { exploreTag = it },
                    )
                }
            }
        }
    }
}

@Composable
private fun ReadyContent(
    figures: List<MythFigure>,
    selectedDate: LocalDate,
    destination: MainDestination,
    detailFigureId: String?,
    settings: UserSettings,
    onSelectDate: (LocalDate) -> Unit,
    onOpenFigure: (String) -> Unit,
    onCloseDetail: () -> Unit,
    onToggleFavorite: (String) -> Unit,
    onContentLevelChange: (ContentLevel) -> Unit,
    exploreQuery: String,
    exploreCategory: String,
    exploreTag: String,
    onExploreQueryChange: (String) -> Unit,
    onExploreCategoryChange: (String) -> Unit,
    onExploreTagChange: (String) -> Unit,
) {
    val figuresByDay = remember(figures) { figures.associateBy { it.dayIndex } }
    val figureById = remember(figures) { figures.associateBy { it.id } }

    if (detailFigureId != null) {
        val figure = figureById[detailFigureId]
        if (figure == null) {
            MissingFigureState(onBack = onCloseDetail)
        } else {
            DetailScreen(
                figure = figure,
                contentLevel = settings.contentLevel,
                isFavorite = figure.id in settings.favoriteIds,
                onContentLevelChange = onContentLevelChange,
                onToggleFavorite = { onToggleFavorite(figure.id) },
                modifier = Modifier.fillMaxSize(),
            )
        }
        return
    }

    when (destination) {
        MainDestination.TODAY -> {
            val dayIndex = MythDayMapper.dayIndexFor(selectedDate)
            val figure = figuresByDay[dayIndex]
            if (figure == null) {
                ContentError(
                    error = MythContentResult.Error(
                        title = "${dayIndex}번째 인물을 찾지 못했어요",
                        detail = "dayIndex가 1부터 365까지 모두 있는지 확인해 주세요.",
                    ),
                    onRetry = { onSelectDate(LocalDate.now()) },
                )
            } else {
                TodayScreen(
                    figure = figure,
                    date = selectedDate,
                    contentLevel = settings.contentLevel,
                    isFavorite = figure.id in settings.favoriteIds,
                    onContentLevelChange = onContentLevelChange,
                    onToggleFavorite = { onToggleFavorite(figure.id) },
                    onPreviousDate = { onSelectDate(selectedDate.minusDays(1)) },
                    onNextDate = { onSelectDate(selectedDate.plusDays(1)) },
                    onToday = { onSelectDate(LocalDate.now()) },
                    onSelectDate = onSelectDate,
                    onOpenDetail = { onOpenFigure(figure.id) },
                    modifier = Modifier.fillMaxSize(),
                )
            }
        }

        MainDestination.EXPLORE -> ExploreScreen(
            figures = figures,
            favoriteIds = settings.favoriteIds,
            query = exploreQuery,
            category = exploreCategory,
            tag = exploreTag,
            onQueryChange = onExploreQueryChange,
            onCategoryChange = onExploreCategoryChange,
            onTagChange = onExploreTagChange,
            onOpenFigure = onOpenFigure,
            onToggleFavorite = onToggleFavorite,
            modifier = Modifier.fillMaxSize(),
        )

        MainDestination.FAVORITES -> FavoritesScreen(
            figures = figures,
            favoriteIds = settings.favoriteIds,
            onOpenFigure = onOpenFigure,
            onToggleFavorite = onToggleFavorite,
            modifier = Modifier.fillMaxSize(),
        )
    }
}

@Composable
private fun LoadingContent() {
    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            CircularProgressIndicator()
            Spacer(Modifier.height(14.dp))
            Text("신화의 문을 여는 중…", style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun ContentError(error: MythContentResult.Error, onRetry: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(30.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(
            text = "🏛️",
            style = MaterialTheme.typography.displaySmall,
        )
        Spacer(Modifier.height(14.dp))
        Text(
            text = error.title,
            style = MaterialTheme.typography.headlineSmall,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(10.dp))
        Text(
            text = error.detail,
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(22.dp))
        Button(onClick = onRetry) { Text("다시 확인") }
    }
}

@Composable
private fun MissingFigureState(onBack: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(32.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("이 인물을 찾지 못했어요.", style = MaterialTheme.typography.titleLarge)
        Spacer(Modifier.height(16.dp))
        Button(onClick = onBack) { Text("목록으로 돌아가기") }
    }
}
