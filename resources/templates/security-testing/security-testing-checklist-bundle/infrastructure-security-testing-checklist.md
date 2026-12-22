# Infrastructure Security Testing

Infrastructure security protects the servers, networks, and cloud resources that host your application. For deeper guidance, see the [SAST DAST pipeline checklist](/checklists/sast-dast-pipeline-checklist/).

- [ ] Verify all servers and containers are patched with the latest security updates.
- [ ] Confirm firewall rules restrict inbound and outbound traffic to only required ports and IPs.
- [ ] Test that SSH access uses key-based authentication and root login is disabled.
- [ ] Validate cloud storage buckets (S3, GCS, Azure Blob) are not publicly accessible by default.
- [ ] Confirm IAM roles follow least-privilege principles and unused permissions are revoked.
- [ ] Test that security groups and network segmentation isolate sensitive components.
- [ ] Verify container images are scanned for vulnerabilities before deployment.
- [ ] Confirm infrastructure as code (Terraform, CloudFormation) is reviewed for misconfigurations.
- [ ] Test that DNS configuration prevents subdomain takeover and spoofing attacks.
- [ ] Validate monitoring and alerting are configured for unauthorized access attempts and anomalies.
