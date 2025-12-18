# Service Account for Cloud Run
resource "google_service_account" "cloud_run_sa" {
  account_id   = "lead-cloud-run-${var.environment}"
  display_name = "Lead Detection Cloud Run Service Account"
}

# Grant necessary permissions
resource "google_project_iam_member" "cloud_run_secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

resource "google_project_iam_member" "cloud_run_sql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.cloud_run_sa.email}"
}

# Cloud Run Service for API
resource "google_cloud_run_service" "api" {
  name     = "lead-api-${var.environment}"
  location = var.region
  
  template {
    spec {
      service_account_name = google_service_account.cloud_run_sa.email
      
      containers {
        image = "gcr.io/${var.project_id}/lead-api:latest"
        
        env {
          name  = "DATABASE_URL"
          value = "postgresql://${var.database_user}:${random_password.db_password.result}@/${var.database_name}?host=/cloudsql/${google_sql_database_instance.lead_db.connection_name}"
        }
        
        env {
          name = "GEMINI_API_KEY"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gemini_api_key.secret_id
              key  = "latest"
            }
          }
        }
        
        env {
          name = "GMAIL_CLIENT_ID"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gmail_client_id.secret_id
              key  = "latest"
            }
          }
        }
        
        env {
          name = "GMAIL_CLIENT_SECRET"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gmail_client_secret.secret_id
              key  = "latest"
            }
          }
        }
        
        env {
          name = "GMAIL_REFRESH_TOKEN"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gmail_refresh_token.secret_id
              key  = "latest"
            }
          }
        }
        
        resources {
          limits = {
            cpu    = "1000m"
            memory = "512Mi"
          }
        }
      }
      
      container_concurrency = 80
      timeout_seconds       = 300
    }
    
    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale" = "0"
        "autoscaling.knative.dev/maxScale" = "10"
        "run.googleapis.com/cloudsql-instances" = google_sql_database_instance.lead_db.connection_name
        "run.googleapis.com/vpc-access-connector" = google_vpc_access_connector.connector.name
      }
    }
  }
  
  traffic {
    percent         = 100
    latest_revision = true
  }
}

# Cloud Run Service for Worker
resource "google_cloud_run_service" "worker" {
  name     = "lead-worker-${var.environment}"
  location = var.region
  
  template {
    spec {
      service_account_name = google_service_account.cloud_run_sa.email
      
      containers {
        image = "gcr.io/${var.project_id}/lead-worker:latest"
        
        command = ["python", "-m", "workers.email_poller"]
        
        env {
          name  = "DATABASE_URL"
          value = "postgresql://${var.database_user}:${random_password.db_password.result}@/${var.database_name}?host=/cloudsql/${google_sql_database_instance.lead_db.connection_name}"
        }
        
        env {
          name = "GEMINI_API_KEY"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gemini_api_key.secret_id
              key  = "latest"
            }
          }
        }
        
        env {
          name = "GMAIL_CLIENT_ID"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gmail_client_id.secret_id
              key  = "latest"
            }
          }
        }
        
        env {
          name = "GMAIL_CLIENT_SECRET"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gmail_client_secret.secret_id
              key  = "latest"
            }
          }
        }
        
        env {
          name = "GMAIL_REFRESH_TOKEN"
          value_from {
            secret_key_ref {
              name = google_secret_manager_secret.gmail_refresh_token.secret_id
              key  = "latest"
            }
          }
        }
        
        resources {
          limits = {
            cpu    = "500m"
            memory = "256Mi"
          }
        }
      }
      
      container_concurrency = 1
      timeout_seconds       = 300
    }
    
    metadata {
      annotations = {
        "autoscaling.knative.dev/minScale" = "0"
        "autoscaling.knative.dev/maxScale" = "1"
        "run.googleapis.com/cloudsql-instances" = google_sql_database_instance.lead_db.connection_name
        "run.googleapis.com/vpc-access-connector" = google_vpc_access_connector.connector.name
      }
    }
  }
  
  traffic {
    percent         = 100
    latest_revision = true
  }
}

# Allow unauthenticated access (configure IAM for production)
resource "google_cloud_run_service_iam_member" "api_public_access" {
  service  = google_cloud_run_service.api.name
  location = google_cloud_run_service.api.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# VPC Access Connector for Cloud SQL
resource "google_vpc_access_connector" "connector" {
  name          = "lead-connector-${var.environment}"
  region        = var.region
  network       = google_compute_network.vpc.name
  ip_cidr_range = "10.8.0.0/28"
}

# Secret Manager secrets
resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "gemini-api-key-${var.environment}"
  
  replication {
    automatic = true
  }
}

resource "google_secret_manager_secret" "gmail_client_id" {
  secret_id = "gmail-client-id-${var.environment}"
  
  replication {
    automatic = true
  }
}

resource "google_secret_manager_secret" "gmail_client_secret" {
  secret_id = "gmail-client-secret-${var.environment}"
  
  replication {
    automatic = true
  }
}

resource "google_secret_manager_secret" "gmail_refresh_token" {
  secret_id = "gmail-refresh-token-${var.environment}"
  
  replication {
    automatic = true
  }
}

