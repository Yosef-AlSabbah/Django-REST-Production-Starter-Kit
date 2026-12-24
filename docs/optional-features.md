# Optional features

These features add nothing to the image or to the running application until you turn
them on. Each needs an extra from `pyproject.toml`. In production, list the extras in
`.env`, set the variables, and run `make prod-up` to rebuild:

```dotenv
EXTRAS=sentry metrics
```

Production refuses to start when a feature is on but its extra is missing. The
development image contains all extras.

## Error tracking

Extra: `sentry`. Reports unhandled errors in requests and tasks.

```dotenv
SENTRY_DSN=https://key@sentry.example.com/1
SENTRY_ENVIRONMENT=production
SENTRY_TRACES_SAMPLE_RATE=0
```

It works with Sentry and with services that accept the same protocol, such as
GlitchTip, which is open source and can be self-hosted. User details, client
addresses, cookies, request bodies, query strings and local variables are not sent;
`core/settings/production.py` controls this. The text of an exception is sent, so keep
personal data out of it. The sample rate, between 0 and 1, turns on performance
tracing.

## Metrics

Extra: `metrics`. Offers request counts and durations in the Prometheus format.

```dotenv
METRICS_ENABLED=True
```

Prometheus reads them from `http://web:8000/metrics` on the network of the stack.
nginx answers 404 for that address, so they are not public.

| Metric | Labels |
| --- | --- |
| `http_requests_total` | `method`, `route`, `status` |
| `http_request_duration_seconds` | `method`, `route` |

The numbers of all processes in a container are combined. They restart from zero with
the container, which Prometheus expects.

## S3-compatible storage

Extra: `s3`. Stores uploads in a bucket instead of the `media` volume. Use it when the
API runs on more than one server.

```dotenv
S3_BUCKET_NAME=uploads
S3_ENDPOINT_URL=https://s3.example.com
S3_REGION_NAME=eu-central-1
S3_ACCESS_KEY_ID=
S3_SECRET_ACCESS_KEY=
```

Leave out `S3_ENDPOINT_URL` for AWS. Self-hosted services with the S3 protocol work as
well. Keep the bucket private: file addresses are signed and expire after an hour.
Existing files are not moved.
