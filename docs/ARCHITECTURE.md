# Architecture

```mermaid
flowchart LR
  B[Browser: Bootstrap, Chart.js] <-->|HTTPS, Socket.IO| F[Flask on Gunicorn, Render]
  S[Sensor simulator or IoT device] -->|REST with API key| F
  F --> D[(PostgreSQL, Neon)]
  F --> M[Joblib model]
  U[UCI dataset] --> P[ml.preprocess] --> T[ml.train] --> M
  P --> I[import-data command] --> D
  G[GitHub] -->|push| F
```

# Database

```mermaid
erDiagram
  users ||--o{ appliances : owns
  users ||--o{ sensor_devices : owns
  users ||--o{ energy_readings : owns
  users ||--o{ predictions : owns
  users ||--o{ electricity_bills : owns
  users ||--o{ recommendations : owns
  sensor_devices |o--o{ energy_readings : sends
  users { int id PK
    string name
    string email
    string password_hash }
  appliances { int id PK
    int user_id FK
    string name
    float power_watts
    float hours_per_day }
  sensor_devices { int id PK
    int user_id FK
    string name
    string api_key_hash }
  energy_readings { int id PK
    int user_id FK
    int device_id FK
    datetime recorded_at
    float power_watts
    float energy_kwh
    string source }
  predictions { int id PK
    int user_id FK
    datetime target_time
    float predicted_kwh
    string model_name }
  electricity_bills { int id PK
    int user_id FK
    date month
    float units_kwh
    decimal tariff_per_kwh
    decimal amount }
  recommendations { int id PK
    int user_id FK
    string message
    float estimated_saving_kwh }
```

Every table also has `created_at`. Readings are indexed on (user_id, recorded_at), and `source` is `historical`, `simulated` or `iot`.
