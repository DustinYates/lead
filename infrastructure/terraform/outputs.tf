output "database_connection_name" {
  value       = google_sql_database_instance.lead_db.connection_name
  description = "Cloud SQL instance connection name"
}

output "api_url" {
  value       = google_cloud_run_service.api.status[0].url
  description = "Cloud Run API service URL"
}

output "worker_url" {
  value       = google_cloud_run_service.worker.status[0].url
  description = "Cloud Run worker service URL"
}

output "database_password_secret" {
  value       = google_secret_manager_secret.db_password.secret_id
  description = "Secret Manager secret ID for database password"
  sensitive   = true
}

