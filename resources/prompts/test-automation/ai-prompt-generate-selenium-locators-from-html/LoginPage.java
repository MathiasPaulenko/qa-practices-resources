import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;

public class LoginPage {
    private final WebDriver driver;

    private final By emailField = By.id("userEmail");
    private final By passwordField = By.id("userPassword");
    private final By rememberMeCheckbox = By.id("rememberMe");
    private final By signInButton = By.cssSelector("#loginForm button[type='submit']");
    private final By forgotPasswordLink = By.linkText("Forgot password?");

    public LoginPage(WebDriver driver) {
        this.driver = driver;
    }

    public void login(String email, String password) {
        driver.findElement(emailField).sendKeys(email);
        driver.findElement(passwordField).sendKeys(password);
        driver.findElement(signInButton).click();
    }

    public void clickForgotPassword() {
        driver.findElement(forgotPasswordLink).click();
    }
}
