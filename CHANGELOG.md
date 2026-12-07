# Changelog

## [0.1.7](https://github.com/jnslmk/baumarkt-mcp/compare/v0.1.6...v0.1.7) (2026-12-07)


### Bug Fixes

* **server:** bound fan-outs to 90s and add per-retailer circuit breaker ([aa229c0](https://github.com/jnslmk/baumarkt-mcp/commit/aa229c0ec4989ad2314aeb0b76958f8cb62e089f))
* **server:** bound fan-outs to 90s and add per-retailer circuit breaker ([9359bc6](https://github.com/jnslmk/baumarkt-mcp/commit/9359bc6869fc8a989ada104ea282f09ce42dd0dc))

## [0.1.6](https://github.com/jnslmk/baumarkt-mcp/compare/v0.1.5...v0.1.6) (2026-11-30)


### Bug Fixes

* **browser:** never pool a context before its leftover pages close ([f4227d9](https://github.com/jnslmk/baumarkt-mcp/commit/f4227d91e3ce7c5619c50845124f47f5dfbc6088))
* **browser:** never pool a context before its leftover pages close ([3feb1c2](https://github.com/jnslmk/baumarkt-mcp/commit/3feb1c2f9b7f0367029f96642b5876f33bb2ba9a))

## [0.1.5](https://github.com/jnslmk/baumarkt-mcp/compare/v0.1.4...v0.1.5) (2026-11-30)


### Bug Fixes

* **browser:** never reuse a wedged context or leak a pool slot on cancel ([1936bc9](https://github.com/jnslmk/baumarkt-mcp/commit/1936bc93fda93bf39451f4a4dbd200ca89afcd11))

## [0.1.4](https://github.com/jnslmk/baumarkt-mcp/compare/v0.1.3...v0.1.4) (2026-11-30)


### Bug Fixes

* **bauhaus:** use the new /search?q= results route ([2cca981](https://github.com/jnslmk/baumarkt-mcp/commit/2cca98135ff297067ecf7a240980cdb383649cb3))
* **browser:** bound every retailer call so a hung renderer cannot wedge the server ([44181c0](https://github.com/jnslmk/baumarkt-mcp/commit/44181c0a2808699291fa3fc10ada8dea7edbaa48))

## [0.1.3](https://github.com/jnslmk/baumarkt-mcp/compare/v0.1.2...v0.1.3) (2026-09-20)


### Bug Fixes

* **ci:** pass PAT to release-please so tag pushes build images ([a9acca3](https://github.com/jnslmk/baumarkt-mcp/commit/a9acca38efb804ba9699e53f1cdf0748b2d14146))

## [0.1.2](https://github.com/jnslmk/baumarkt-mcp/compare/v0.1.1...v0.1.2) (2026-09-20)


### Bug Fixes

* **scraper:** fail loud on malformed bauhaus responses ([a3d5fb0](https://github.com/jnslmk/baumarkt-mcp/commit/a3d5fb07ba9850198e4b04eb01928b10d0d6e860))
* **scraper:** harden retailer fetch and parsing ([3a5e93c](https://github.com/jnslmk/baumarkt-mcp/commit/3a5e93cd5d356c827b694e9aa4055fb82df7ae13))


### Documentation

* **scraper:** explain bauhaus guard asymmetry ([2e1c741](https://github.com/jnslmk/baumarkt-mcp/commit/2e1c741f2824df72c13d3379aa98bea695c9e0bb))
