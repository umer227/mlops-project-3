// Runs at every Jenkins start: (re)creates the CI/CD job from the project's Jenkinsfile.
import jenkins.model.Jenkins
import jenkins.model.JenkinsLocationConfiguration
import org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition
import org.jenkinsci.plugins.workflow.job.WorkflowJob

def j = Jenkins.get()
def loc = JenkinsLocationConfiguration.get()
loc.setUrl('http://localhost:8090/')
loc.save()

def name = 'iris-mlops-cicd'
def job = j.getItem(name) ?: j.createProject(WorkflowJob, name)
job.setDescription('Iris MLOps CI/CD: validate -> compile -> train/register (Kubeflow + MLflow) -> deploy (3 replicas) -> smoke test (NGINX)')
job.setDefinition(new CpsFlowDefinition(new File('/project/Jenkinsfile').text, true))
job.save()
println "Job '${name}' created/updated from /project/Jenkinsfile"
