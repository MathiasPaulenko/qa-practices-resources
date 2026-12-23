package app.frontrow.qa

import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.action.ViewActions.click
import androidx.test.espresso.action.ViewActions.scrollTo
import androidx.test.espresso.assertion.ViewAssertions.matches
import androidx.test.espresso.matcher.ViewMatchers.isDisplayed
import androidx.test.espresso.matcher.ViewMatchers.withContentDescription
import androidx.test.espresso.matcher.ViewMatchers.withResourceName
import androidx.test.espresso.matcher.ViewMatchers.withText
import androidx.test.ext.junit.rules.ActivityScenarioRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.facebook.react.ReactActivity
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class NativeDemoEspressoTest {
  @get:Rule
  val activityRule = ActivityScenarioRule(ReactActivity::class.java)

  @Test
  fun nativeDemo_incrementsTwiceAndCloses() {
    onView(withResourceName("screen.events")).check(matches(isDisplayed()))

    onView(withResourceName("tab.debug")).perform(click())
    onView(withResourceName("screen.debug")).check(matches(isDisplayed()))

    onView(withResourceName("debug.openNativeDemo")).perform(scrollTo(), click())

    onView(withContentDescription("nativeDemo.incrementButton")).check(matches(isDisplayed()))
    onView(withContentDescription("nativeDemo.counter")).check(matches(withText("0")))

    onView(withContentDescription("nativeDemo.incrementButton")).perform(click())
    onView(withContentDescription("nativeDemo.incrementButton")).perform(click())
    onView(withContentDescription("nativeDemo.counter")).check(matches(withText("2")))

    onView(withContentDescription("nativeDemo.closeButton")).perform(click())
    onView(withResourceName("screen.debug")).check(matches(isDisplayed()))
  }
}
