# Changelog

All notable changes to this experiment infrastructure are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [baseline-v1.0] — 2026-04-28
### Added
- Initial frozen experimental infrastructure (constitution, allow-lists,
  prompt templates, 10 specs, drivers, schemas, CI, statistical analysis).
- Pilot M0 specification.
- Automation-bias questionnaire (adapted from Zhou et al., ICSE '26).

### Frozen
- `constitution.yaml` (SEC-001 … SEC-010 + dependency_validation: strict).
- `tools/versions.lock` (scanner versions and DB cut-off date).
- `experiment_protocol.md` (model→service mapping, acceptance criteria).
