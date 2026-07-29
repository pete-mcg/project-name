---
title: Quick start
---

# Quick Start

Copy the example environment file:

```shell
cp .env.example .env
```

The only setting controls the message returned by the backend:

```env
PROJECT_NAME_GREETING="Hello, world!"
```

Build and start the application:

```shell
task up
```

Open `http://localhost:8080`.

## Other Commands

```shell
# Rebuild the image and restart the application
task rebuild

# Stop the application
task down
```
