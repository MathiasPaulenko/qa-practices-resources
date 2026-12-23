/** Minimal Android emulator configuration for Detox 20.51.4. */
module.exports = {
  testRunner: {
    args: {
      config: 'e2e/jest.config.js',
    },
  },
  apps: {
    'android.debug': {
      type: 'android.apk',
      binaryPath: '../../.frontrow/android/app/build/outputs/apk/debug/app-debug.apk',
      build:
        'cd ../../.frontrow && npm ci && cd android && ./gradlew assembleDebug assembleAndroidTest -DtestBuildType=debug',
    },
  },
  devices: {
    emulator: {
      type: 'android.emulator',
      device: {
        avdName: process.env.ANDROID_AVD ?? 'Pixel_6_API_36',
      },
    },
  },
  configurations: {
    'android.emu.debug': {
      device: 'emulator',
      app: 'android.debug',
    },
  },
};
