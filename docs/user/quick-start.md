---
title: Quick start
---

# Quick Start

## 1. Configure the environment file

Copy the example environment file:

```shell
cp .env.example .env
```

The only setting controls the message returned by the backend:

```env
PROJECT_NAME_GREETING="Hello, world!"
```

## 2. Start the application

Build and start the application:

```shell
task app:start
```

Open `http://localhost:8080`.

## Other Commands

```shell
# Rebuild the image and restart the application
task app:rebuild

# Stop the application
task app:stop
```
