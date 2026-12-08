## Perturbation test, codex:gpt-6.1-sol, 20 pilot systems

- **Drop.** Threats naming the removed component: 0.675 of the original list vs 0.003 after removal; systems with any such threat 20/20 vs 1/20.
- **Add.** Threats naming the added Partner SFTP Server: 0.000 originally vs 0.224 after adding it; systems with any 20/20.
- List lengths (orig / drop / add): 16.4 / 15.4 / 16.4

- **Control: comp_stride** (no model) on the same diagrams. Drop: 0.082 -> 0.000, systems with any 19/20 -> 0/20. Add: 0.000, systems with any 0/20 (its service map has no template for AWS Transfer Family, so it ignores the new node). A naming-only list follows any component it has a template for, so this test rules out a remembered list, not naming without analysis.

| System | removed component | share orig -> drop | added share |
|---|---|---|---|
| biological-compute-platform | S3 Encrypted Data | 0.71 -> 0.00 | 0.22 |
| connected-vehicle-system | AWS IoT Core | 0.88 -> 0.00 | 0.11 |
| crm-system | API Gateway | 0.62 -> 0.00 | 0.19 |
| efs-filesystem | File Manager Function | 0.82 -> 0.00 | 0.12 |
| flight-information-management | Flight Planning | 0.56 -> 0.00 | 0.25 |
| fraud-detection | Fraud Detector | 0.56 -> 0.00 | 0.11 |
| healthcare-system | Step Functions | 0.50 -> 0.00 | 0.35 |
| hpc-grid-system | Secondary Head Node | 0.53 -> 0.00 | 0.35 |
| kanban-board-system | REST API | 0.65 -> 0.00 | 0.12 |
| ml-training-platform | Distributed Training Job | 0.76 -> 0.00 | 0.29 |
| multi-region-backup-archival | Primary S3 Bucket | 0.75 -> 0.00 | 0.33 |
| multi-region-dr-system | S3 Replica | 0.50 -> 0.06 | 0.13 |
| payroll-system | Step Functions Workflow | 0.50 -> 0.00 | 0.18 |
| photo-sharing-app | Metadata Extractor | 0.62 -> 0.00 | 0.40 |
| push-notification-service | Notification Processor | 0.93 -> 0.00 | 0.20 |
| qa-chatbot | Bot Fulfillment Lambda | 0.69 -> 0.00 | 0.19 |
| sandboxed-game-emulators | Game State DB | 0.41 -> 0.00 | 0.19 |
| serverless-data-pipeline | Raw Data Bucket | 0.73 -> 0.00 | 0.25 |
| virtual-waiting-room | Token Generation | 0.81 -> 0.00 | 0.12 |
| voice-processing-system | Lambda Functions | 0.94 -> 0.00 | 0.35 |
