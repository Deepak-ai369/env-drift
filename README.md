# env-drift

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Your app works on your machine and crashes in staging because someone forgot to add a variable to the server's `.env`. `env-drift` compares `.env.example` with real env files and tells you what is missing, blank or undocumented.

- Missing: key is in the example but not set
- Empty: example has a value, real file is blank
- Undocumented: key is set but not in the example (dead config)
- Exit code 1 on missing or empty keys, so it can fail a CI job

No dependencies. Java 11+.

## Run

```bash
mkdir out && javac -d out src/main/java/dev/deepak/envdrift/EnvDrift.java
java -cp out dev.deepak.envdrift.EnvDrift samples/.env.example samples/.env
```

Pass more than one env file to check staging and prod in one go.

## Sample output

```
== samples/.env
  MISSING (in example, not set):
    - REDIS_URL
    - SMTP_HOST
  EMPTY (example has a value, this is blank):
    - JWT_SECRET
  UNDOCUMENTED (set, not in example):
    - OLD_FEATURE_FLAG
```

## License

MIT, see [LICENSE](LICENSE).
