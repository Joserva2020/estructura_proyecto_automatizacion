// Requiere un agente Linux con Python 3.10 o superior instalado.
pipeline {
  agent any

  parameters {
    string(name: 'BASE_URL', defaultValue: '', description: 'URL base de la aplicación a probar')
  }

  environment {
    BASE_URL = "${params.BASE_URL}"
    CI = 'true'
    // Credenciales: guárdalas en Jenkins > Credentials y enlázalas con withCredentials o credentials('id').
  }

  stages {
    stage('Instalar') {
      steps {
        sh 'python3 -m venv .venv'
        sh '.venv/bin/pip install -r requirements.txt'
        sh '.venv/bin/playwright install --with-deps chromium'
      }
    }
    stage('Pruebas') {
      steps {
        sh '.venv/bin/pytest'
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'reports/**, test-results/**', allowEmptyArchive: true
    }
  }
}
