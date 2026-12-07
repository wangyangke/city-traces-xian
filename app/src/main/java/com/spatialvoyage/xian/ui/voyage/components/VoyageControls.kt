package com.spatialvoyage.xian.ui.voyage.components

import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.design.Button
import com.pico.spatial.ui.design.ButtonColors
import com.pico.spatial.ui.design.ButtonDefaults
import com.pico.spatial.ui.design.Text
import com.spatialvoyage.xian.domain.model.Site
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

@Composable
internal fun TourButton(
    label: String, selected: Boolean = false, enabled: Boolean = true,
    onScene: Boolean = false, modifier: Modifier = Modifier,
    colors: ButtonColors? = null, onClick: () -> Unit,
) {
    val resolved = colors ?: when {
        selected -> ButtonDefaults.buttonColors(containerColor = VoyageColors.bronze, contentColor = VoyageColors.ink)
        onScene -> ButtonDefaults.buttonColors(containerColor = VoyageColors.ink, contentColor = VoyageColors.paper)
        else -> ButtonDefaults.buttonColors()
    }
    Button(onClick = onClick, modifier = modifier, colors = resolved, enabled = enabled) { Text(label) }
}

@Composable
internal fun Cover(site: Site, modifier: Modifier) {
    val assets = LocalContext.current.assets
    val bitmap by produceState<ImageBitmap?>(null, site.coverPath) {
        value = null
        value = withContext(Dispatchers.IO) {
            assets.open(site.coverPath).use { BitmapFactory.decodeStream(it)?.asImageBitmap() }
        }
    }
    Box(modifier.clip(RoundedCornerShape(20.dp))) {
        bitmap?.let { Image(it, contentDescription = site.caption, Modifier.fillMaxSize(), contentScale = ContentScale.Crop) }
    }
}
