# Jenkins LTS + the tools the Jenkinsfile needs (kubectl, terraform, KFP SDK, MLflow client)
FROM jenkins/jenkins:lts

USER root
ARG KUBECTL_VERSION=v1.34.0
ARG TERRAFORM_VERSION=1.17.3
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv curl unzip ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && curl -fsSLo /usr/local/bin/kubectl "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl" \
 && chmod +x /usr/local/bin/kubectl \
 && curl -fsSLo /tmp/tf.zip "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_linux_amd64.zip" \
 && unzip -q /tmp/tf.zip terraform -d /usr/local/bin && rm /tmp/tf.zip
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir kfp==2.18.3 mlflow-skinny==2.22.2

USER jenkins
# no setup wizard; the job is created from /project/Jenkinsfile at start-up
ENV JAVA_OPTS="-Xmx384m -Djenkins.install.runSetupWizard=false"
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
COPY init.groovy.d/ /usr/share/jenkins/ref/init.groovy.d/
