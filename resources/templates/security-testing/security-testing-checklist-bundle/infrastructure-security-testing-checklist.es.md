# Testing de Seguridad de Infraestructura

La seguridad de infraestructura protege los servidores, redes y recursos cloud que alojan tu aplicación. Para una guía más profunda, consulta el [checklist de pipeline SAST DAST](/checklists/sast-dast-pipeline-checklist/).

- [ ] Verifica que todos los servidores y contenedores estén parcheados con las últimas actualizaciones de seguridad.
- [ ] Confirma que las reglas de firewall restrinjan el tráfico entrante y saliente solo a puertos e IPs necesarios.
- [ ] Testea que el acceso SSH use autenticación basada en claves y el login de root esté deshabilitado.
- [ ] Valida que los buckets de cloud storage (S3, GCS, Azure Blob) no sean públicamente accesibles por defecto.
- [ ] Confirma que los roles de IAM sigan el principio de mínimo privilegio y los permisos no usados sean revocados.
- [ ] Testea que los security groups y la segmentación de red aíslen componentes sensibles.
- [ ] Verifica que las imágenes de contenedor se escaneen por vulnerabilidades antes del despliegue.
- [ ] Confirma que la infraestructura como código (Terraform, CloudFormation) se revise por misconfiguraciones.
- [ ] Testea que la configuración de DNS prevenga subdomain takeover y ataques de spoofing.
- [ ] Valida que el monitoreo y alerting estén configurados para intentos de acceso no autorizado y anomalías.
