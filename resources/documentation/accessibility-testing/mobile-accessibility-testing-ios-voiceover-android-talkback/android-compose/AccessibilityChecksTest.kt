package com.qapractices.accessibility

import androidx.activity.ComponentActivity
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.sizeIn
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.test.junit4.accessibility.enableAccessibilityChecks
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.tryPerformAccessibilityChecks
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.dp
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.filters.SdkSuppress
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
@SdkSuppress(minSdkVersion = 34)
class AccessibilityChecksTest {
    @get:Rule
    val composeTestRule = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun loginFixturePassesComposeAccessibilityChecks() {
        composeTestRule.enableAccessibilityChecks()
        composeTestRule.setContent { LoginAccessibilityFixture() }

        composeTestRule.onRoot().tryPerformAccessibilityChecks()
        composeTestRule.onNodeWithContentDescription("Sign in").performClick()
        composeTestRule.onRoot().tryPerformAccessibilityChecks()
    }
}

@Composable
private fun LoginAccessibilityFixture() {
    var email by remember { mutableStateOf("") }
    var submitted by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .background(Color.White)
            .padding(16.dp)
    ) {
        BasicTextField(
            value = email,
            onValueChange = { email = it },
            modifier = Modifier
                .fillMaxWidth()
                .sizeIn(minHeight = 56.dp)
                .background(Color(0xFFF4F4F4))
                .padding(16.dp)
                .semantics { contentDescription = "Email address" }
        )
        Box(
            modifier = Modifier
                .padding(top = 16.dp)
                .sizeIn(minWidth = 48.dp, minHeight = 48.dp)
                .background(Color(0xFF004FC4))
                .semantics(mergeDescendants = true) {
                    contentDescription = "Sign in"
                    role = Role.Button
                }
                .clickable(role = Role.Button) { submitted = true }
                .padding(horizontal = 20.dp, vertical = 14.dp)
        ) {
            androidx.compose.foundation.text.BasicText(
                text = if (submitted) "Signing in" else "Sign in",
                style = TextStyle(color = Color.White)
            )
        }
    }
}
