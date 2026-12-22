// BackgroundSync.swift — BGAppRefreshTask registration, scheduling and
// handler with rate limiting. iOS 15+, requires the fetch background mode
// in Info.plist (BGTaskSchedulerPermittedIdentifiers).
import BackgroundTasks
import Foundation

final class BackgroundSync {
    static let taskIdentifier = "com.example.sync" // Placeholder: your task identifier

    // Register once, early in application(_:didFinishLaunchingWithOptions:).
    func register() {
        BGTaskScheduler.shared.register(
            forTaskWithIdentifier: Self.taskIdentifier,
            using: nil
        ) { task in
            self.handle(task: task as! BGAppRefreshTask)
        }
    }

    // Schedule the next refresh — at least ~15 minutes out, or the
    // system stops honoring requests.
    func schedule() {
        let request = BGAppRefreshTaskRequest(identifier: Self.taskIdentifier)
        request.earliestBeginDate = Date(timeIntervalSinceNow: 15 * 60)
        try? BGTaskScheduler.shared.submit(request)
    }

    private func handle(task: BGAppRefreshTask) {
        // Always reschedule before doing work — the task won't repeat otherwise.
        schedule()

        let operation = SyncOperation()
        task.expirationHandler = { operation.cancel() }
        operation.completionBlock = {
            task.setTaskCompleted(success: !operation.isCancelled)
        }
        OperationQueue().addOperation(operation)
    }
}
