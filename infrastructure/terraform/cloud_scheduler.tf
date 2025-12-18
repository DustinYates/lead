# Cloud Scheduler Job to trigger worker periodically
resource "google_cloud_scheduler_job" "email_poller" {
  name        = "lead-email-poller-${var.environment}"
  description = "Trigger email polling worker every minute"
  schedule    = "*/1 * * * *"  # Every minute
  time_zone   = "UTC"
  region      = var.region
  
  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_service.worker.status[0].url}/"
    
    oidc_token {
      service_account_email = google_service_account.cloud_run_sa.email
    }
  }
  
  depends_on = [google_cloud_run_service.worker]
}

