package com.habittracker.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.unit.sp
import androidx.compose.ui.unit.dp

private val LightColors = lightColorScheme(
    primary = Primary600,
    secondary = Primary600,
    secondaryContainer = Primary100,
    onSecondaryContainer = Color(0xFF123D33),
    surfaceTint = Primary600,
    tertiary = Color(0xFF477DB3),
    background = Gray50,
    surface = Gray0,
    surfaceBright = Gray0,
    surfaceDim = Gray100,
    surfaceContainerLowest = Gray0,
    surfaceContainerLow = Gray25,
    surfaceContainer = Gray50,
    surfaceContainerHigh = Gray100,
    surfaceContainerHighest = Gray100,
    surfaceVariant = Gray50,
    onPrimary = Color.White,
    onSecondary = Gray0,
    onBackground = Gray900,
    onSurface = Gray900,
    onSurfaceVariant = Gray600,
    outline = Gray200,
    outlineVariant = Gray100,
    error = Color(0xFFB3261E),
    errorContainer = Color(0xFFFCE8E6),
    onErrorContainer = Color(0xFF601410),
    primaryContainer = Primary100,
    onPrimaryContainer = Color(0xFF123D33),
    onError = Gray0,
    inverseSurface = Gray900,
    inverseOnSurface = Gray50,
    inversePrimary = Color(0xFF70D8C6),
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFF70D8C6),
    onPrimary = Color(0xFF00382F),
    primaryContainer = Color(0xFF17463D),
    onPrimaryContainer = Color(0xFFD1F4EA),
    secondary = Color(0xFFA1D3C7),
    onSecondary = Color(0xFF14362F),
    secondaryContainer = Color(0xFF23453D),
    onSecondaryContainer = Color(0xFFD1F4EA),
    tertiary = Color(0xFFA4C9F5),
    background = Color(0xFF101720),
    onBackground = Color(0xFFE7EDF5),
    surface = Color(0xFF18222D),
    surfaceBright = Color(0xFF344455),
    surfaceDim = Color(0xFF101720),
    surfaceContainerLowest = Color(0xFF0D141C),
    surfaceContainerLow = Color(0xFF141E28),
    surfaceContainer = Color(0xFF1D2935),
    surfaceContainerHigh = Color(0xFF273442),
    surfaceContainerHighest = Color(0xFF344455),
    onSurface = Color(0xFFE7EDF5),
    surfaceVariant = Color(0xFF273442),
    onSurfaceVariant = Color(0xFFBBC8D8),
    outline = Color(0xFF7D8CA0),
    outlineVariant = Color(0xFF344455),
    error = Color(0xFFFFB4AB),
    onError = Color(0xFF690005),
    errorContainer = Color(0xFF762520),
    onErrorContainer = Color(0xFFFFDAD6),
    inverseSurface = Gray100,
    inverseOnSurface = Gray900,
    inversePrimary = Primary600,
)

private val AppTypography = Typography(
    displaySmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 32.sp,
        lineHeight = 38.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = (-0.6).sp,
        fontFeatureSettings = "tnum",
    ),
    headlineMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 28.sp,
        lineHeight = 34.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = (-0.4).sp,
    ),
    headlineSmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 24.sp,
        lineHeight = 32.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = (-0.3).sp,
    ),
    titleLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 20.sp,
        lineHeight = 27.sp,
        fontWeight = FontWeight.Bold,
        letterSpacing = (-0.2).sp,
    ),
    titleMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 16.sp,
        lineHeight = 24.sp,
        fontWeight = FontWeight.SemiBold,
    ),
    titleSmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 16.sp,
        lineHeight = 24.sp,
        fontWeight = FontWeight.SemiBold,
    ),
    bodyLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 16.sp,
        lineHeight = 25.sp,
    ),
    bodyMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 14.sp,
        lineHeight = 23.sp,
    ),
    bodySmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 13.sp,
        lineHeight = 19.sp,
    ),
    labelLarge = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 14.sp,
        lineHeight = 20.sp,
        fontWeight = FontWeight.SemiBold,
    ),
    labelMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 13.sp,
        lineHeight = 20.sp,
        fontWeight = FontWeight.Medium,
    ),
    labelSmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontSize = 12.sp,
        lineHeight = 16.sp,
        fontWeight = FontWeight.Medium,
    ),
)

private val AppShapes = Shapes(
    small = RoundedCornerShape(8.dp),
    medium = RoundedCornerShape(12.dp),
    large = RoundedCornerShape(16.dp),
    extraLarge = RoundedCornerShape(20.dp),
)

data class AppSemanticColors(
    val success: Color,
    val warning: Color,
    val finance: Color,
    val spending: Color,
    val lottery: Color,
    val notes: Color,
)

private val LightSemanticColors = AppSemanticColors(
    success = Color(0xFF207249),
    warning = Color(0xFF895100),
    finance = Color(0xFF286AAA),
    spending = Color(0xFF734DAE),
    lottery = Color(0xFF895100),
    notes = Color(0xFF9D4665),
)
private val DarkSemanticColors = AppSemanticColors(
    success = Color(0xFF84DBA9),
    warning = Color(0xFFFFC477),
    finance = Color(0xFFA4C9F5),
    spending = Color(0xFFD0B8F5),
    lottery = Color(0xFFF6C37B),
    notes = Color(0xFFF4AFCA),
)
val LocalAppSemanticColors = staticCompositionLocalOf { LightSemanticColors }

@Composable
fun HabitTrackerTheme(darkTheme: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    CompositionLocalProvider(LocalAppSemanticColors provides (if (darkTheme) DarkSemanticColors else LightSemanticColors)) {
        MaterialTheme(
            colorScheme = if (darkTheme) DarkColors else LightColors,
            typography = AppTypography,
            shapes = AppShapes,
            content = content,
        )
    }
}
