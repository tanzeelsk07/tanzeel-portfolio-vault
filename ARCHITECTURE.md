# Architecture — Portfolio & 51-Demo Technical Vault

```mermaid
flowchart TD
  Hub["index.html (VFX Hero + 51-Card Vault + Resume Deck)"]
  Hub --> Demos["demos/<id>.html (51 Standalone Interactive Apps)"]
  Hub --> Explorer["repo.html?id=<id> (Offline/Online Repo Browser)"]
  Explorer --> Snapshot["repos-data.js (Verbatim Index)"]
  Explorer --> Zips["downloads/<id>.zip (51 Archives)"]
  Hub --> Tools["tools/* (4 Enterprise Python CLI + Live Web Apps)"]
  Hub --> Resume["resume.html (Print-Ready 3-Page Resume)"]
```
