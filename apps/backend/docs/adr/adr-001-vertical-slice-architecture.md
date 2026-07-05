# ADR-001: Vertical Slice Architecture

## Status
Accepted

## Context
Krishivo is a complex modular agricultural platform. Traditionally, architectures rely on horizontal layers (e.g., controllers, services, repositories) where every new feature changes multiple directories. This introduces coupling and makes it difficult to isolate domains.

## Decision
We will adopt **Vertical Slice Architecture (VSA)**. The application will be organized around business capabilities (modules) rather than technical horizontal layers.
- Modules live in `app/modules/`.
- Each module contains all layers required to implement its features (`api`, `application`, `domain`, `infrastructure`, `common`, `tests`).

## Consequences
- Changes related to a specific business capability are co-located within the module folder.
- Increased readability and cohesive modules.
- Hard boundary isolation between modules will be enforced by automated architecture checks.
