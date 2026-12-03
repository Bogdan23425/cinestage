# CineStage

[![CI](https://github.com/Bogdan23425/cinestage/actions/workflows/ci.yml/badge.svg)](https://github.com/Bogdan23425/cinestage/actions/workflows/ci.yml)

Ticketing API for a cinema and concert operator: seat holds without double
sales, payments through monobank and Binance Pay, signed tickets with a
rotating QR code.

> Status: early development. Milestone M0 (repository skeleton).
> See the [roadmap](https://github.com/users/Bogdan23425/projects/3).

## Stack

Python 3.14 · FastAPI · PostgreSQL · Redis · SQLAlchemy · Alembic · arq · uv

## Quick start

```bash
git clone https://github.com/Bogdan23425/cinestage.git
cd cinestage
make install
make hooks
make check
```

## Documentation

- Software requirements specification: [English](docs/SPEC.en.md) · [Русский](docs/SPEC.ru.md)
- Client design specification: [English](docs/DESIGN.en.md) · [Русский](docs/DESIGN.ru.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## License

[MIT](LICENSE)
