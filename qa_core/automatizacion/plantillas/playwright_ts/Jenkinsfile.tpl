// Requiere un agente Linux con Node.js 20 o superior instalado.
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
        sh 'npm ci'
        sh 'npx playwright install --with-deps chromium'
      }
    }
    stage('Pruebas') {
      steps {
        sh 'npx playwright test'
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'playwright-report/**, test-results/**', allowEmptyArchive: true
    }
  }
}
