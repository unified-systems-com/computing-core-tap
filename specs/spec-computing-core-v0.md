# Computing Core Plugin Specification

## Philosophy

The Computing Core plugin provides the vendor-neutral primitives needed to describe modern computing systems above hardware and below higher-level cloud-provider and application-domain abstractions. It is the layer where TAP begins to talk about virtual machines, containers, operating systems, filesystems, interfaces, IP addressing, ports, processes, programs, and network connections in a way that applies across cloud and on-prem environments.

The demarcation line for v0 is intentional. This plugin starts above physical hardware and below provider-specific infrastructure modeling. It should not try to describe chassis, disks, routers, switches, or specialized cloud constructs in provider-native terms. It should also avoid prematurely collapsing into product- or business-level concepts such as "service" and "application" where the project has not yet agreed on stable semantics.

The plugin favors durable primitives over convenience abstractions. If a concept is likely to remain meaningful across Linux hosts, containers, virtual machines, public clouds, and on-prem environments, it belongs here. If it is provider-specific, orchestration-specific, or still semantically fuzzy, it should be deferred or modeled in a more specific plugin.

Networking is an especially important part of this layer. v0 should model the stable pieces of IP-based networking that are useful for graph traversal and system understanding without overcommitting to packet-level or datagram-level modeling. That means durable endpoint and session concepts now, with richer flow and protocol work later.

## Goals

|    |              |                                                                 |
| :---: | ---       | ---                                                             |
| 1. | Vendor-Neutral | Models capture generic computing and IP-networking primitives rather than provider-specific resources |
| 2. | Durable      | v0 prioritizes concepts likely to survive across environments and future plugins |
| 3. | Expressive   | Relationships favor semantically meaningful edge types over generic catch-all links |
| 4. | Dimensioned  | Every TAP-managed type in the plugin uses meaningful `tap.computing` default dimensions |
| 5. | Evolvable    | The plugin leaves clear room for deeper protocol, flow, and provider-integration work later |

## Requirements

| RID | Name | Status | Notes |
| --- | --- | :---: | --- |
| req-computing-core-scope | [Plugin Scope](#plugin-scope) | Proposed | Defines what Computing Core covers and excludes |
| req-computing-core-dimensions | [Dimension Strategy](#dimension-strategy) | Proposed | `tap.computing` dimensions and dimension-node experiment |
| req-computing-core-models | [Model Catalog](#model-catalog) | Proposed | Vendor-neutral model set for compute, storage, runtime, and networking |
| req-computing-core-ip | [IP Version Support](#ip-version-support) | Proposed | IPv4 and IPv6 are first-class supported capabilities |
| req-computing-core-ports | [Port Modeling](#port-modeling) | Proposed | Ports are first-class nodes with simple v0 state semantics |
| req-computing-core-network | [Network Modeling](#network-modeling) | Implemented | `network`: a named address space keyed by `name`, which is the `tap.computing.network_name` value and fixed once written; holds a list of CIDR ranges, stored canonically |
| req-computing-core-loopback | [Loopback Address Modeling](#loopback-address-modeling) | Implemented | `loopback_address`: a loopback address keyed to its host `(tap.computing.host, address)`; `DEFINES_LOOPBACK_ADDRESS` containment from the host |
| req-computing-core-interface | [Network Interface Modeling](#network-interface-modeling) | In Development | `network_interface` keyed `(tap.computing.host, interface_name)`, contained by its host, using its addresses; MAC is a property, `null` when unobserved |
| req-computing-core-tcp | [TCP Connection Modeling](#tcp-connection-modeling) | Proposed | TCP connections are modeled as nodes rather than edges |
| req-computing-core-application-flow | [Application Flow Modeling](#application-flow-modeling) | Implemented | `application_flow`: name and description only, keyless; `APPLICATION_FLOW_SOURCE` and `APPLICATION_FLOW_DESTINATION` (names deliberately not `<ACTION>_<OBJECT>`), open at both ends; a flow retires with either end, through its `COMPOUND_EDGE` declaration (core 0.4.3) |
| req-computing-core-host | [Host Modeling](#host-modeling) | Implemented | One `host` type for every OS-bearing environment; physical-versus-virtual is `kind`; keyed `(tap.computing.host_type, stable_id)` |
| req-computing-core-host-group | [Host Group Modeling](#host-group-modeling) | Implemented | `host_group`: a named set of hosts, keyed `(tap.computing.host_group_type, stable_id)`; open group type, each named and documented by the plugin that writes it; `MEMBER_OF_HOST_GROUP` host -> group, a reference |
| req-computing-core-image-facts | [Container Image Facts](#container-image-facts) | Implemented | Architecture on any host, and size, layer count and build time on an image host; nullable, outside the key |
| req-computing-core-image-tag | [Image Tag Modeling](#image-tag-modeling) | Implemented | `image_tag`: a registry, repository and tag name that points at image hosts through `TAGS_IMAGE`; a short Docker Hub reference is expanded so every writer's tags join |
| req-computing-core-image-index | [Image Index Modeling](#image-index-modeling) | Implemented | `INDEXES_PLATFORM_IMAGE`: an image index (multi-platform manifest list) lists a platform image; image host to image host, a reference, written only from evidence |
| req-computing-core-registry | [Container Registry Modeling](#container-registry-modeling) | Proposed | `container_registry` and `container_repository` (keyed by canonical registry and repository), `CONTAINS_REPOSITORY`, `STORES_IMAGE` (evidence only) and `RESOLVES_TO_IMAGE` (a tag's current answer, may be an index); an optional, unknown-by-default `tag_immutable` on the repository; additive to v0.16.4 |
| req-computing-core-kubernetes | [Kubernetes Runtime Placement](#kubernetes-runtime-placement) | In Development | First cut: `kubernetes_cluster` keyed `(tap.computing.kubernetes_cluster_type, stable_id)`; `kubernetes_namespace`, `kubernetes_pod` and `kubernetes_node` keyed by uid; `kubernetes_container` keyed `(pod_uid, name)`; six edges; a node's machine is a `host` under a new host type |
| req-computing-core-os-accounts | [OS Accounts And Groups](#os-accounts-and-groups) | Implemented | `os_user` / `os_group` live in one host's account database, keyed to it; `user` retired |
| req-computing-core-package | [Package Modeling](#package-modeling) | Implemented | `package`: one release of an apk/deb/rpm/pypi/npm package, keyed `(ecosystem, distro, name, version)`; `distro` is the building distribution, or `none` for a language ecosystem |
| req-computing-core-source-package | [Source Package Modeling](#source-package-modeling) | Implemented | `source_package`: the source a binary package is built from (an apk origin, an rpm source RPM), keyed `(ecosystem, distro, name, version)` (the distribution that built it, as for `package`); every package draws `DERIVES_FROM_SOURCE_PACKAGE` to it (an rpm only when its source RPM is stated) |
| req-computing-core-package-stream | [Package Stream Modeling](#package-stream-modeling) | Implemented | `package_stream`: one binary or source package name as a distribution release ships it from one repository, every version, keyed `(ecosystem, distro, repository, name)`; what a distribution vendor's per-package statement is about |
| req-computing-core-library | [Library Modeling](#library-modeling) | Implemented | `library`: code built or vendored outside a package manager; whether it carries cryptography is an edge, not a column |
| req-computing-core-operating-system | [Operating System Modeling](#operating-system-modeling) | Implemented | `operating_system`: keyed `(os_id, version_id, build_id)` so a rolling distro's placeholder VERSION_ID does not merge builds |
| req-computing-core-crypto-provider | [Crypto Provider Modeling](#crypto-provider-modeling) | Implemented | `crypto_provider`: a cryptographic implementation found in an artifact and its FIPS-boundary disposition; no key material |
| req-computing-core-inventory-edges | [Software Inventory Edges](#software-inventory-edges) | Implemented | `INSTALLS_PACKAGE`, `DERIVES_FROM_SOURCE_PACKAGE`, `SHIPS_LIBRARY`, `LOADS_LIBRARY`, `RUNS_OPERATING_SYSTEM`, `CARRIES_CRYPTO_PROVIDER`; all references |
| req-computing-core-runtime-edges | [Runtime Edges](#runtime-edges) | Implemented | `RUNS_PROGRAM` (any node runs a program) and `RUNS_IMAGE` (any node runs a container-kind host, the image host); open source, references |
| req-computing-core-program-identity | [Program Identity](#program-identity) | Implemented | A `program` is a running instance, keyed `(runs_on, program_name, path, entry)`: `runs_on` is the canonical reference of the node that runs it, `entry` what an interpreter runs; no command line is stored |
| req-computing-core-package-dependency | [Package Dependencies](#package-dependencies) | Implemented | `REQUIRES_PACKAGE`: the dependency links an SBOM lists between packages; a reference, no properties |
| req-computing-core-program-package | [Program Root Package](#program-root-package) | Implemented | `RUNS_PACKAGE`: the package whose code is the program itself, the root of the program's dependency closure; a reference, no properties, drawn by whoever knows it |
| req-computing-core-program-package-declared | [Declared Program Roots](#program-root-package) | Backlog | The SBOM generator declares each image's program roots and the parser draws `RUNS_PACKAGE` from them |
| req-computing-core-program-key | [Program Key Use](#program-key-use) | Implemented | `USES_KEY`: a program uses this private key, public key or file (a TLS key a server reads); a reference, no properties |
| req-computing-core-module | [Module Modeling](#module-modeling) | Implemented | `module`: a unit of source code in a language (a Python package, a Go package, a JavaScript module), with where it sits and how large it is; no code is stored. |
| req-computing-core-module-edges | [Module Edges](#module-edges) | Implemented | `LOADS_MODULE` (a program loads a module), `CONTAINS_MODULE` (a package, library or module contains a module) and `IMPORTS_MODULE` (a module imports a module, with a count). |
| req-computing-core-module-symbol | [Module Symbols](#module-edges) | Backlog | Classes, functions and variables inside a module, populated later; calls between components. |
| req-computing-core-sbom-document | [SBOM Document](#sbom-document) | Implemented | `sbom_document`: the record that one SBOM existed (content digest, revision lineage, signer), never its body; `DESCRIBES_HOST` |
| req-computing-core-sbom-parse | [SBOM Parser](#sbom-parser) | Implemented | A pure, Django-free CycloneDX 1.4-1.7 parser: bytes in, a typed batch of packages, libraries, source packages, the operating system and edges out; fails closed |
| req-computing-core-sbom-source-auth | [SBOM From An Authenticated Source](#sbom-from-an-authenticated-source) | Implemented | A fourth ingest outcome, `source-authenticated`: an unsigned document fetched from a system the caller authenticated to is parsed, and recorded as never signature-verified |
| req-computing-core-sbom-vulns | [SBOM Vulnerabilities](#sbom-vulnerabilities) | Implemented | `parse_cyclonedx_vulnerabilities`: the pure, verified-only reader of a scanned CycloneDX document's `vulnerabilities[]` into neutral records (vulnerabilities, matches against the nodes `parse_cyclonedx` makes, detecting tools); names no compliance vocabulary |
| req-computing-core-sbom-build | [SBOM Builder](#sbom-builder) | Implemented | The mirror of the parser: a throwaway CycloneDX document built from packages on the grid, carrying what a scanner matches on |
| req-computing-core-file-format-record | [SBOM Document As A Format Record](#sbom-document-as-a-format-record) | Implemented | An `sbom_document` is the format record of a held file, joined by core's `FILE_CONTENTS` where the instance has a file store; its parse outcome is kept apart from its authentication |
| req-computing-core-file-held-as | [Host File Held As](#host-file-held-as) | Implemented | `HELD_AS__computing_core`: a file observed on a host to the `tap_file` that holds its copy, written only when TAP holds one |
| req-computing-core-protocols | [Protocol Scope](#protocol-scope) | Proposed | v0 stops just above layer four with generic application protocol modeling |
| req-computing-core-edges | [Edge Types](#edge-types) | Proposed | Expressive edge family for structural and runtime relationships |
| req-computing-core-reference | [Reference Data](#reference-data) | Proposed | Dimension nodes and any seed taxonomy data |
| req-computing-core-validation | [Plugin Validation](#plugin-validation) | Proposed | Structural validation now; deeper levels encouraged before publication |
| req-computing-core-nongoals | [v0 Non-Goals](#v0-non-goals) | Proposed | Explicitly deferred concerns |

### Plugin Scope
----
RID: `req-computing-core-scope`

Status: `Proposed`

The Computing Core plugin models modern computing infrastructure primitives above hardware and below provider-specific cloud resources and higher-level product/application abstractions.

#### Implementation

The plugin covers:

- compute runtime units such as virtual machines and containers
- host/runtime environment such as operating systems
- storage primitives such as filesystems and files
- runtime execution primitives such as programs and processes
- network attachment primitives such as interfaces, IP addresses, subnets, and ports
- transport/session primitives such as TCP connections
- generic application-protocol concepts above transport but below concrete protocols like HTTP or DNS

The plugin excludes in v0:

- physical hardware
- provider-native infrastructure resources such as virtual networks, block-storage volumes, static public addresses, and subnets
- deep network packet or hop modeling
- concrete application protocols such as HTTP, TLS, DNS, SSH, and SMTP
- unstable higher-level concepts such as "service" and "application" until those semantics are better defined

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-scope-1 | Above Hardware | Proposed | The plugin starts at the virtual-machine/container layer rather than modeling physical hardware. | `host` is in scope under this reading: it is the OS-bearing environment ("host/runtime environment such as operating systems" above) and carries no CPU, chassis, NIC or serial, so a workstation `host` is not hardware modelling (computing-core#8). |
| req-computing-core-scope-2 | Vendor Neutral | Proposed | v0 models generic primitives rather than provider-native resources. | |
| req-computing-core-scope-3 | Stable Semantic Focus | Proposed | Ambiguous higher-level concepts are deferred until TAP defines them more clearly. | |

#### Future

Later work may split networking and protocol concerns into dedicated plugins or use additional dimensions to distinguish networking subdomains while preserving Computing Core as the foundational generic layer.

### IP Version Support
----
RID: `req-computing-core-ip`

Status: `Proposed`

IPv6 is a first-class supported capability alongside IPv4.

#### Implementation

The plugin should be designed so IPv4 and IPv6 work naturally anywhere generic IP concepts appear. At minimum, this includes:

- `ip_address`
- `ip_subnet`
- `network_interface` relationships to addresses
- any port and connection modeling that depends on address identity

IPv6 support should not be treated as an afterthought or left to provider-specific plugins. If a generic computing/networking concept can apply to IP addressing, the v0 design should assume both IPv4 and IPv6 are in scope unless there is a concrete reason to defer a detail explicitly.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-ip-1 | IPv4 And IPv6 Supported | Proposed | Generic IP primitives support both IPv4 and IPv6. | |
| req-computing-core-ip-2 | Interface Relationships Support IPv6 | Proposed | Interface-to-address relationships accommodate IPv6 without special-case redesign. | |
| req-computing-core-ip-3 | No IPv4-Only Assumptions | Proposed | v0 model design avoids accidental IPv4-only assumptions in generic computing primitives. | |
| req-computing-core-ip-4 | Host-Scoped Addresses Refused | Implemented | `ip_address` refuses loopback (`127.0.0.0/8`, `::1`), wildcard (`0.0.0.0`, `::`) and link-local (`169.254.0.0/16`, `fe80::/10`) addresses, and an IPv4-mapped IPv6 address carrying one. An `ip_address` is one address shared by every observer that sees it; these three mean something different on each machine or link, so a shared node would join unrelated machines. The refusal names where loopback belongs (`loopback_address`). Ruled by George 2026-11-12 (aws-build Q37). | `tests/test_network_and_loopback.py::TestIpAddressRefusals`. Validation only: a row written before this change is not rewritten. `port` holds no address yet, so it has nothing to refuse; the address joins `port` with the network-keyed address work. |
| req-computing-core-ip-6 | Address Keyed Per Network | Implemented | `ip_address` declares `NATURAL_KEY = (dimension:tap.computing.network_name, address)`. The network is stamped on the envelope (`Internet` for every public address, the operator-declared network name for a private one), required on create and fixed once written; 10.0.0.5 in two networks is two nodes. | `tests/test_network_keys.py`. Ruled by George 2026-11-11 (aws-build Q17a) as a column; moved to the dimension 2026-11-24 (unified-systems-com/tap#1355, Q2). |
| req-computing-core-ip-7 | IPv4-Mapped Spelling Is IPv4 | Implemented | `address` is `GenericIPAddressField(unpack_ipv4=True)`: an IPv4-mapped IPv6 spelling (`::ffff:10.0.0.5`) is stored, keyed and found as the IPv4 address (`10.0.0.5`), so two observers that spell one address differently reach one node. A real IPv6 address is unchanged, and a mapped host-scoped address is still refused (`-ip-4`). A database from before the TAP 0.6.0 migration reset is reloaded, not upgraded, so no stored row keeps the mapped spelling. | `tests/test_ipv4_mapped.py::TestIpAddress`, `::TestPort`. Ruled by George 2026-11-24 (tenable Q67). |

### Dimension Strategy
----
RID: `req-computing-core-dimensions`

Status: `Proposed`

Every TAP-managed type in the plugin uses meaningful `tap.computing` default dimensions, and the plugin experiments with explicit dimension nodes to document those categories.

#### Implementation

The plugin uses `tap.computing` as its core domain dimension key. Each model and edge type should declare a category value meaningful to the part of the computing stack it represents, for example:

- `host`
- `runtime`
- `storage`
- `network`
- `protocol`
- `identity`

These values should remain small, reviewable, and durable in v0. The purpose is not to create a deep ontology on day one, but to force the plugin to locate each type within the computing domain explicitly.

The plugin also experiments with explicit dimension nodes representing those categories, including explanatory descriptions of what each category means and why it exists. This is intended as a practical trial of TAP's optional dimension-node concept rather than a claim that the full dimension-node design is complete.

##### Web-Native Marker (future `web_core` seam)
----
RID: `req-computing-core-web-marker`

The `web_host` and `web_document` types were added under demo-time scope creep
above the plugin's intended "below service/application" line. To keep that
creep cleanly reversible, every web-native type (and any future web-native edge) carries a second
dimension `tap.web: native` alongside its `tap.computing` stack-layer value.
This is an explicit future seam: a later `web_core` plugin can lift every
web-native type and edge in one shot by matching on the `tap.web` key, without
having to disentangle them from the genuine computing primitives. `tap.web`
also previews that plugin's eventual domain dimension key.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-dimensions-1 | Default Dimensions Required | Proposed | Each model declares meaningful `DEFAULT_DIMENSIONS` using the `tap.computing` key. | |
| req-computing-core-dimensions-2 | Edge Default Dimensions Required | Proposed | Each edge definition declares meaningful `default_dimensions` using the `tap.computing` key. | |
| req-computing-core-dimensions-3 | Small Category Set | Proposed | v0 uses a small, reviewable set of `tap.computing` values rather than ad hoc proliferation. | |
| req-computing-core-dimensions-4 | Dimension Node Experiment | Proposed | The plugin seeds dimension nodes explaining the chosen categories and their intent. | |
| req-computing-core-dimensions-5 | Network-Scope Dimension Node | Implemented | The seed declares `tap.computing.network_name` with a fixed id: the network an address belongs to, valued by a `network` node's name (`Internet` for every public address), open, and `usable_in_keys` (`ip_address` and `port` key on it, `req-computing-core-dimensions-11`). It is declared here before anything stamps it, because dimension nodes are never minted on demand. | Ruled by George 2026-11-12 (aws-build Q47, Q50). `tests/test_dimension_seed.py` |
| req-computing-core-dimensions-6 | Host-Scope Dimension Node | Implemented | The seed declares `tap.computing.host` with a fixed id: the host a thing belongs to, valued by the host's natural key as the spine stores it (`host_type\|stable_id`), open, and `usable_in_keys`. Host-scoped types key on it (`req-computing-core-dimensions-11`); on `ip_address` it is an ordinary dimension that changes when the address moves hosts. | Ruled by George 2026-11-12 (aws-build Q49a, Q49c, Q50). `tests/test_dimension_seed.py` |
| req-computing-core-dimensions-7 | Kubernetes Cluster Dimension Node | Implemented | The seed declares `tap.computing.kubernetes_cluster` with a fixed id: the cluster a thing runs in, valued by the cluster's natural key as the spine stores it (`kubernetes_cluster_type\|stable_id`), open. Stamped on pods, containers and namespaces; a scope label, never part of a natural key. | Ruled by George 2026-11-12 (aws-build Q53). `tests/test_dimension_seed.py` |
| req-computing-core-dimensions-8 | Kubernetes Namespace Dimension Node | Implemented | The seed declares `tap.computing.kubernetes_namespace` with a fixed id: the namespace a thing belongs to, valued by the namespace's natural key (its `uid`), open. Stamped on pods and containers, and on the namespace itself with its own value; a scope label, never part of a natural key. | Ruled by George 2026-11-12 (aws-build Q53). `tests/test_dimension_seed.py` |
| req-computing-core-dimensions-9 | Cloud Dimension Node | Implemented | The seed declares `tap.computing.cloud`: the cloud provider a thing belongs to, named by the cloud plugin that stamps it, open, never part of a natural key. computing_core owns it because clouds are a computing concern, not core's. Its id is fixed (`019dd143-3e8f-73e4-b0fa-e62ac923065d`) and is the id a cloud plugin's earlier cloud dimension node carried, so identity carries over; only computing_core seeds it, and each cloud plugin documents the value it stamps in its own spec. | Ruled by George 2026-11-12 (aws-build Q56). `tests/test_dimension_seed.py` |
| req-computing-core-dimensions-10 | Credential Dimension Node | Implemented | The seed declares `tap.computing.credential` with a fixed id: the kind of credential a thing is, **open**, never part of a natural key. Its description documents the starting vocabulary (`access_key`, `password`, `ssh_key`, `certificate`, `api_key`, `token`, `crypto_key`, `secret_store` and `mfa_device`), and the node declares no `values`, so a plugin uses a documented kind where one fits rather than coining a near-synonym, and a kind nobody has documented yet is not refused. One dimension, so one indexed filter finds every credential across all plugins and the value splits the kinds; a type whose instances are credentials declares it in its defaults. `crypto_key` covers a cloud key-management service's keys and this plugin's `private_key` and `public_key`, which carry it beside `tap.computing: storage`; `secret_store` covers a container of credentials (a cloud secret manager's secret, an encrypted configuration parameter); `password` covers login profiles and service-specific username/password credentials. `mfa_device` covers a multi-factor device bound to an identity (a virtual MFA device). Identities, policies and things that only reference a credential do not carry it. Named credential, not secret: certificates and public keys are not secret, and TAP already says secret for the credentials it holds itself. A new kind is documented by adding it to the description, shipped in a new seed batch. | Ruled by George 2026-11-23 (aws-build Q146a-c; computing-core#97); open, with `mfa_device` added, 2026-11-24 (Q151a, d). `tests/test_dimension_seed.py` |
| req-computing-core-dimensions-11 | Identity Dimensions | Implemented | Every dimension a computing_core natural key names is seeded with `usable_in_keys: true`: `tap.computing.host_type` and `tap.computing.kubernetes_cluster_type` (new; open, with their conventions in the "in use" tables here and in `key_dimensions.py`), `tap.computing.host_group_type` (added 2026-12-10 for `host_group`, open, `req-computing-core-host-group-2`), `tap.computing.host` and `tap.computing.network_name`. The keys name them through `tap_grid.natural_key.dimension_entry`, so no type carries a string column standing in for a dimension. | `tests/test_dimension_seed.py::TestIdentityDimensions`. unified-systems-com/tap#1355; ruled by George 2026-11-24 (dimensional-reload Q1, Q3 reading B, Q2). |
| req-computing-core-web-marker-1 | Web-Native Dual Tag | Proposed | `web_host`/`web_document` and any web-native edges carry `tap.web: native` alongside their `tap.computing` value, so a future `web_core` split is a one-shot lift by `tap.web`. | The two web edges were retired 2026-10-02 (computing-core#25). |

#### Open Questions

Should `tap.computing` values be a tightly closed vocabulary enforced by validation, or should the plugin start with conventions only and tighten later once query patterns emerge?

### Model Catalog
----
RID: `req-computing-core-models`

Status: `Proposed`

The plugin declares vendor-neutral TAP-managed models organized by compute, runtime, storage, and networking concerns.

#### Implementation

The initial v0 model set is:

| Category | Models | Notes |
| --- | --- | --- |
| Compute | `host`, `host_group`; planned: `virtual_machine`, `container` | `host` is built (one type, `kind` says which environment); `host_group` is built since 2026-12-10 ([Host Group Modeling](#host-group-modeling)); the two planned rows can still be minted as specialisations if a consumer needs them |
| Runtime | `operating_system`, `program`, `process`; built since 2026-10-14: `operating_system`, `package`, `library`, `crypto_provider`; since 2026-10-15 `source_package`; since 2026-10-21 `module` | Operating context plus executable/runtime units, and the software inventory of a host: see [Package](#package-modeling), [Source Package](#source-package-modeling), [Library](#library-modeling), [Operating System](#operating-system-modeling), [Crypto Provider](#crypto-provider-modeling) |
| Storage | `storage_volume`, `filesystem`, `file` | Generic storage abstraction plus mounted and contained data |
| Networking | `network`, `network_interface`, `ip_address`, `loopback_address`, `ip_subnet`, `port` | Stable IP-stack primitives |
| Transport/Protocol | `tcp_connection`, `application_protocol`; built since 2026-10-19: `application_flow` | Session node plus protocol abstraction above layer four, and the aggregate of traffic between a source and a destination: see [Application Flow](#application-flow-modeling) |
| Identity | `os_user`, `os_group` | Accounts and groups defined in one host's account database. A person is `identity_core__human`, not a computing_core type; `user` was retired 2026-10-08 |
| Web (web-native) | `web_host`, `web_document` | Internet hosts and URL-addressed documents; carry the `tap.web` marker (see below) |

Definitions and intent:

- **virtual_machine**: a guest compute environment managed above physical hardware
- **container**: a containerized execution environment
- **operating_system**: the OS environment associated with a virtual machine or container host; built, keyed by os-release `ID`, `VERSION_ID` and a build identifier ([Operating System Modeling](#operating-system-modeling))
- **package**: one release of a package a package manager installs ([Package Modeling](#package-modeling))
- **source_package**: the source a binary package is built from; an apk origin, a deb `Source:`, an rpm source RPM ([Source Package Modeling](#source-package-modeling))
- **package_stream**: one binary or source package name as a distribution release ships it from one repository, across every version; the subject of a vendor's per-package statement ([Package Stream Modeling](#package-stream-modeling))
- **library**: code an application imports or links that was built or vendored outside a package manager ([Library Modeling](#library-modeling))
- **crypto_provider**: a cryptographic implementation found in an artifact, with its FIPS-boundary disposition ([Crypto Provider Modeling](#crypto-provider-modeling))
- **program**: a running instance: the bundle of processes triggered by the execution of an executable on a host, keyed by what runs it ([Program Identity](#program-identity))
- **process**: a concrete runtime process
- **storage_volume**: a generic storage backing unit such as a block-backed logical volume
- **filesystem**: a mounted or mountable filesystem namespace
- **file**: a filesystem object tracked as a durable artifact when meaningful, keyed by the container that holds its path and the path (req-computing-core-file-identity-1)
- **network_interface**: an operating-system-level interface such as `eth0`, `eth1`, or virtual equivalents
- **network**: a named address space (a VPC, a corporate network, the Internet) whose name is the `tap.computing.network_name` value; see [Network Modeling](#network-modeling)
- **ip_address**: a generic IPv4 or IPv6 address, shareable across observers; loopback, wildcard and link-local addresses are refused (`req-computing-core-ip-4`)
- **loopback_address**: a loopback address on one host, keyed to it; see [Loopback Address Modeling](#loopback-address-modeling)
- **ip_subnet**: a generic IPv4 or IPv6 subnet or prefix
- **port**: a transport endpoint identified primarily by port number and transport family
- **tcp_connection**: a TCP session represented as a node
- **application_flow**: a conceptual aggregate of traffic between a source and a destination, a node the sender and receiver hang from by two edges ([Application Flow](#application-flow-modeling))
- **application_protocol**: a generic protocol concept that rides above transport and can later branch into specific protocols
- **host**: a computing environment that runs an operating system and executes programs (workstation, server, VM, container, CI runner, cloud dev environment); see [Host Modeling](#host-modeling)
- **host_group**: a named set of hosts that some authority keeps together (a provider's scaling group, the hosts an operator groups together); hosts join it by `MEMBER_OF_HOST_GROUP`, a reference. See [Host Group Modeling](#host-group-modeling)
- **os_user**: an account in one host's own account database (`/etc/passwd`, a Windows local account); not a person. See [OS Accounts And Groups](#os-accounts-and-groups)
- **os_group**: a group in one host's own account database (`/etc/group`, a Windows local group)
- **web_host**: a named internet host that serves content over HTTP(S), identified by hostname (e.g. `cisa.gov`). For external/unmanaged hosts this models the serving origin, not its internal compute.
- **web_document**: a document retrievable at a URL over HTTP(S) (e.g. the CISA KEV catalog). Distinct from `file`, which is a filesystem object keyed by its container and path; a web document is network-delivered content addressed by URL.

Relationship simplification for v0:

- `program` runs on `operating_system`
- `operating_system` runs on `virtual_machine` or `container`

This is intentionally simpler than trying to model every possible runtime or orchestration path on the first pass.

No type carries a free-form `configuration` field. Eight types (`network_interface`, `ip_address`, `port`,
`tcp_connection`, `program`, `file`, `public_key`, `private_key`) had one from the July 2026 monorepo
extraction, but no collector fills it, and a verbatim record with no reader is only a place for secret
material (a private key's, a config file's contents) or personal data to collect, so only promoted columns
are stored. Migration `0004_drop_unused_configuration` removed it. For the same reason a `program` does not store its command line (`req-computing-core-program-identity-4`).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-models-1 | Generic Primitive Set | Proposed | v0 declares a vendor-neutral set of computing primitives rather than provider-native resources. | |
| req-computing-core-models-2 | Program Included | Proposed | The model set distinguishes `program` from `process` and leaves higher-level `application` semantics deferred. | |
| req-computing-core-models-3 | Storage Volume Included | Proposed | The model set includes a generic `storage_volume` abstraction to support later provider integration. | |
| req-computing-core-models-4 | Application Deferred | Proposed | The plugin does not define a generic `application` or `service` model in v0. | |
| req-computing-core-models-5 | User Is Generic Person | Deprecated | Withdrawn 2026-10-08 (computing-core#27): a person is `identity_core__human`, and the generic `user` type duplicated it. The type is retired, not redefined; see `req-computing-core-os-accounts-5`. | |
| req-computing-core-models-6 | Web-Native Primitives | Proposed | The plugin models `web_host` (internet host serving over HTTP(S)) and `web_document` (URL-addressed document), distinct from `file`. Both carry the `tap.web` marker. | Demo-time scope creep above the vendor-neutral line; see `req-computing-core-web-marker`. |
| req-computing-core-models-7 | No Free-Form Record | Implemented | No type declares `configuration`, and a `create_node` write carrying it is refused. | `tests/test_no_free_form_record.py` |

#### Open Questions

- Whether `operating_system` should represent a concrete installed OS instance, an OS family/version descriptor, or support both patterns may need additional design work during implementation.
- Whether `container` should always imply an underlying operating-system context directly or only through its host/runtime environment may need refinement once real container observations are modeled.

### Port Modeling
----
RID: `req-computing-core-ports`

Status: `Proposed`

Ports are first-class nodes whose primary identity is transport plus port number.

#### Implementation

The important durable field on a port is its port number. In v0, the plugin should support:

- well-known and registered server-side ports
- client-side ephemeral or unknown ports: the *unknown number* is `port_number = null` (grid convention); the *ephemeral signal* (number unknown but known to be ephemeral) is a separate observation, deferred to a future `is_ephemeral`/`role` field rather than overloaded onto `null` or a sentinel — see Future
- a simple port state field distinct from the numeric port identity

The v0 port state vocabulary should stay intentionally small:

- `listening`
- `bound`
- `connected`
- `closed`

This avoids overloading the port number while leaving room to express whether a port is merely bound, actively listening, or participating in a connection.

Ports should support more than one observational shape in v0:

- a structural shape where a port is attached to a known network interface
- an observational shape where a port is known to be available at an IP address even when the interface is not known

This is important because some data sources, such as network scanners, may observe only an IP address, port, and program path. The model should allow those observations without forcing creation of pseudo, assumed, or unknown network-interface nodes.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-ports-1 | Port Node Exists | Proposed | Ports are modeled as nodes, not only as integers embedded in other records. | |
| req-computing-core-ports-2 | Ephemeral Convention | Proposed | `port_number = null` means the port number is unobserved. The ephemeral/client-role signal is carried by a separate (future) `is_ephemeral`/`role` field, not overloaded onto `null`; "match any port" is a rule concept, out of scope for observation Port nodes. | Applies grid `req-grid-node-observation` (`null` = unobserved); see Future. |
| req-computing-core-ports-3 | Separate Port State | Proposed | Port state is modeled separately from the port number. | |
| req-computing-core-ports-4 | Interface Optional For Observation | Proposed | A port may be related directly to an IP address even when no concrete network interface is known. | |
| req-computing-core-ports-5 | Port Keyed Per Address | Implemented | `port` declares `NATURAL_KEY = (dimension:tap.computing.network_name, address, transport, port_number)`; `address`, `transport` and `port_number` are required columns and the network is the envelope's dimension, as for `ip_address`. `state` stays outside the key. A null `port_number` (unobserved, ports-2) cannot be keyed and is refused, and `address` is refused when it is loopback, wildcard or link-local, as on `ip_address` (`-ip-4`). | `tests/test_network_keys.py`. Ruled by George 2026-11-10 and 2026-11-11 (aws-build Q17a); network moved to the dimension 2026-11-24 (unified-systems-com/tap#1355). |
| req-computing-core-ports-6 | Available At Its Address | Implemented | `AVAILABLE_AT_IP_ADDRESS__computing_core` connects only `port` → `ip_address`, drawn to the address whose network and address are the port's own key. It is a reference: the address outlives the port. It says only that the port is reachable there, not which interface or program serves it. | George, 2026-11-24 (qualys Q47b): restores the `port -AVAILABLE_AT-> ip_address` shape from the pruned 2026-07-08 candidate set, for a source (Qualys) that reports open ports per host. Nothing yet enforces the address match, as for host-scoped containment (#106). Direction is not refused either: `port` and `ip_address` declare no edge lists, because declaring one would refuse the edges other plugins draw to them (tenable's `OBSERVED_ON_PORT__tenable`, `ABOUT_ADDRESS__tenable`). `tests/test_network_keys.py::TestAvailableAt` |
| req-computing-core-ports-7 | IPv4-Mapped Spelling Is IPv4 | Implemented | `port.address` unpacks an IPv4-mapped spelling as `ip_address.address` does (`-ip-7`), so one address written two ways keys one port. | `tests/test_ipv4_mapped.py::TestPort`. Ruled by George 2026-11-24 (tenable Q67). |

#### Future
- **Ephemeral / role signal (`is_ephemeral` or `role`).** Disentangle the pre-convention `port_number = null` overload (originally "wildcard / ephemeral / unknown"). Under the grid convention `null` means only *number unobserved*; the positive fact "this is a client-side ephemeral port" — true even when the number is unknown — belongs in its own field. Add a nullable `is_ephemeral` boolean, or a richer `role` enum (`client` / `server` / `listening`) with ephemerality derivable, deciding bool-vs-role when built. The new field follows the grid field-observation convention itself (nullable = unobserved, carrying its own `x-tap-absence`). "Match any port" wildcard semantics, if ever needed, live on a rule/policy node, not on an observed Port. Named, not built.

### Network Modeling
----
RID: `req-computing-core-network`

Status: `Implemented`

A `network` is one address space in which an address names one machine: a VPC, a corporate network, the Internet. `10.0.0.5` in one network and `10.0.0.5` in another are different machines, which is why an address-bearing node carries the network's name in the `tap.computing.network_name` dimension. The `network` node is where that name is described: what it is, and which ranges it holds. Ruled by George 2026-11-12 (aws-build Q36, Q40, Q42).

#### Implementation

| field | meaning |
| --- | --- |
| `name` | The value of `tap.computing.network_name`. Identity (`NATURAL_KEY = ("name",)`). Fixed once written. |
| `description` | What the network is, for a human reader. |
| `ranges` | The CIDR ranges the network holds, IPv4 and IPv6. Null = not stated (the `Internet` network states none). |

**The name is fixed.** Every address in a network is keyed by its name, so renaming a network would silently move every one of them. A write that changes an existing network's `name` is refused; a new name is a new network.

**Ranges are a list, stored canonically.** A network can hold many ranges, and one range can belong to a network that spans several VPCs. Each range must be a CIDR with no host bits set: `10.0.0.1/8` could mean an address or a range, so it is refused rather than guessed. Before each write is validated and compared with the stored row, the list is rewritten in canonical text (IPv6 lower-case and compressed), duplicates dropped, IPv4 before IPv6, then by address, so two observers' spellings of one range agree. This runs in `Network.prepare_for_write`, core's write hook, not in a `save` override: core compares a write with the stored row before it saves and skips a write that changes nothing (tap `req-grid-history-reobservation`), so a re-observation in another spelling is compared in canonical form and leaves no history row and no new version (computing-core-tap#93).

Who creates networks is the collector's concern, not this type's: an operator's config, an IPAM scope, or one per VPC created as the collector goes.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-network-1 | Keyed By Name | Implemented | `network` declares `NATURAL_KEY = ("name",)`; `name` is required and non-blank. | `tests/test_network_and_loopback.py::TestNetwork::test_found_again_by_name`, `::test_name_required` |
| req-computing-core-network-2 | Ranges Validated And Canonical | Implemented | `ranges` is null or a list of CIDR strings with no host bits set; it is stored canonical, de-duplicated and sorted. A re-import in another spelling of the same ranges is unchanged: one history row, version 1. | `::TestNetwork::test_create_with_ranges_stored_canonically`, `::test_bad_ranges_refused`, `::TestNormaliseRanges`, `::TestNetworkReobservation` |
| req-computing-core-network-3 | Name Fixed Once Written | Implemented | A write changing an existing network's `name` is refused with a message saying a new name is a new network; `description` and `ranges` may change. | `::TestNetwork::test_name_fixed_once_written`, `::test_description_and_ranges_may_change` |

### Loopback Address Modeling
----
RID: `req-computing-core-loopback`

Status: `Implemented`

A `loopback_address` is a loopback address (`127.0.0.0/8`, `::1`) as one host has it. Every machine has its own `127.0.0.1`, so it cannot be an `ip_address` (`req-computing-core-ip-4`). It gives a host's loopback listeners somewhere to live. Ruled by George 2026-11-12 (aws-build Q37, Q39).

#### Implementation

**Natural key.** `(tap.computing.host, address)`, the pattern `os_user` uses: the host-scope dimension, valued by the host's own spine key and stamped on the envelope, then the address. A natural key may name it because it is `usable_in_keys` (`req-grid-entity-natural-key-28`, unified-systems-com/tap#1355), and it is fixed on the row once written. `127.0.0.1` on two hosts is two nodes.

**Edge.**

| edge | sentence | kind |
| --- | --- | --- |
| `DEFINES_LOOPBACK_ADDRESS__computing_core` | `<host> DEFINES_LOOPBACK_ADDRESS <loopback_address>` | containment: the address exists only as part of the host and retires with it (`host.CONTAINMENT_EDGES`) |

The grid checks the edge's endpoint types, not that the source host's spine key equals the address's `tap.computing.host`; the collector draws it to the host it names. That is the same contract as `DEFINES_OS_USER` and `DEFINES_OS_GROUP`.

Only loopback is modelled. Wildcard and link-local addresses are refused on `ip_address` and have no type of their own yet.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-loopback-1 | Keyed To The Host | Implemented | `loopback_address` declares `NATURAL_KEY = (dimension:tap.computing.host, address)`, both required. One address on two hosts is two nodes. | `tests/test_network_and_loopback.py::TestLoopbackAddress::test_same_address_on_two_hosts_is_two_nodes`, `::test_key_fields_required` |
| req-computing-core-loopback-2 | Loopback Only | Implemented | `address` must be a loopback address; anything else is refused. An IPv4-mapped spelling (`::ffff:127.0.0.1`) is refused with the plain form to use, so one address has one key. | `::TestLoopbackAddress::test_loopback_accepted`, `::test_non_loopback_refused`, `::test_ipv4_mapped_spelling_refused` |
| req-computing-core-loopback-3 | Contained By Its Host | Implemented | `DEFINES_LOOPBACK_ADDRESS` connects only `host` -> `loopback_address`; deleting the host with `cascade="contained"` retires the address. | `::TestDefinesLoopbackAddress` |

### Network Interface Modeling
----
RID: `req-computing-core-interface`

Status: `In Development`

A `network_interface` models an operating-system-level interface (`eth0`, a virtual equivalent). It is keyed to its host by the name the host's operating system gives it, `(tap.computing.host, interface_name)`, the same host-scope pattern `os_user` and `loopback_address` use. The host contains it (`CONTAINS_NETWORK_INTERFACE`), and it uses its addresses (`USES_IP_ADDRESS`), which are references. Its hardware address is carried by `mac_address`, which is a concrete application of the grid-wide field-observation convention (`tap_grid` `req-grid-node-observation`): a data source may observe an interface without its MAC — a scanner that sees the interface name but never captures the hardware address — so the field uses `mac_address = null` to mean **"hardware address unobserved or not applicable"**, distinct from `""`. This is the same convention `port_number = null` applies (`req-computing-core-ports-2`); both defer to the grid requirement for the full taxonomy, the FLIP known-vs-unknown-unknown hinge, and the lint-deviation rule.

`null` is therefore the deliberate "unobserved" representation for `mac_address` specifically; the interface's other string fields (`name`, `state`) use `default=""` because their empty case is a genuine empty string, not an unobserved one. The absence semantics are **declared**, not merely commented: `FIELD_CRUD_SCHEMA["mac_address"]["x-tap-absence"]` carries `null_default`, `empty_is_meaningful`, a `description`, and a Phase-2-reserved `not_applicable` clause (`permitted: true` — a loopback/virtual interface has no MAC by nature), and auto-publishes through `SERVICE_CRUD_SCHEMA` to external readers and Gryphon (grid `req-grid-node-observation-6`). Per the grid convention's DJ001 rule, the model field also carries `# noqa: DJ001  (req-computing-core-interface-1)` as the lint-silencer; the `x-tap-absence` annotation is the authoritative source of truth.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-interface-1 | MAC Unobserved Convention | Proposed | `mac_address = null` represents an interface whose hardware address was not observed or is not applicable, distinct from `""`. | Applies grid `req-grid-node-observation`; authorizes the model's `# noqa: DJ001  (req-computing-core-interface-1)`. |
| req-computing-core-interface-2 | Keyed To The Host By Name | Implemented | `network_interface` declares `NATURAL_KEY = (dimension:tap.computing.host, interface_name)`, both required and `interface_name` non-empty. One name on two hosts is two interfaces, and an interface observed without a MAC is found again by its name. The MAC is never part of the key: a source can see an interface without its hardware address, and a MAC can be absent or randomised. | George, 2026-11-24 (qualys Q45): the first consumer that writes interfaces owns the key (computing-core-tap#32). Qualys can return a cloud instance's MAC empty. `tests/test_network_and_loopback.py::TestNetworkInterface` |
| req-computing-core-interface-3 | Contained By Its Host | Implemented | `CONTAINS_NETWORK_INTERFACE__computing_core` connects only `host` → `network_interface`, one per interface, drawn to the host its `tap.computing.host` names; deleting the host with `cascade="contained"` retires its interfaces. | `::TestContainsNetworkInterface` |
| req-computing-core-interface-4 | Uses Its Addresses | Implemented | `USES_IP_ADDRESS__computing_core` connects only `network_interface` → `ip_address`. It is a reference: an address is shared across observers in its network and can move, so it does not retire with the interface or the host. | `::TestUsesIpAddress` |

### TCP Connection Modeling
----
RID: `req-computing-core-tcp`

Status: `Proposed`

TCP connections are modeled as nodes rather than direct edges.

#### Implementation

A TCP connection is represented as a node so TAP can attach:

- connection lifecycle state
- timing and observation metadata
- explanatory and dependency edges
- higher-layer protocol relationships

Edges are created in the direction of session creation:

- client port to TCP connection node
- TCP connection node to server port

This allows an `application_protocol` node to express that it relies on a specific TCP connection without collapsing transport and application flow into a single edge.

The v0 TCP connection state vocabulary should align with the classic RFC 793 lifecycle states rather than port states.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-tcp-1 | Connection Is Node | Proposed | A TCP connection is represented as a node. | |
| req-computing-core-tcp-2 | Directional Session Edges | Proposed | Session edges go from the client side to the connection node and from the connection node to the server side. | |
| req-computing-core-tcp-3 | Connection State Separate | Proposed | TCP lifecycle state lives on the connection, not on the port. | |
| req-computing-core-tcp-4 | Protocol Attachment Point | Proposed | Higher-layer protocol nodes may attach to the TCP connection node. | |

#### Future

Consider a future `udp_flow` model if real use cases emerge, and consider whether any later `ip_flow` concept should share that modeling direction. Deeper packet-hop or path modeling is intentionally deferred until TAP has a concrete need and a stable semantics for representing network hops.

### Application Flow Modeling
----
RID: `req-computing-core-application-flow`

Status: `Implemented`

An application flow is a node, `computing_core__application_flow`, with two edges: the sender points at it and it points at the receiver.

#### Implementation

The model has two fields, `name` and `description`, both strings and neither required. It is not a `tcp_connection`: a connection is a transport session some source system observes between two ports, and a flow is the aggregate a person names above it ("customers reach tap-web"), however many connections carry it.

**Keyless, on purpose.** The model declares `NATURAL_KEY = KEYLESS` with this reason, approved by George 2026-10-19 and kept verbatim: *An application flow is a conceptual aggregate of traffic between a source and a destination; no source system observes it, so it has no stable identifier to key on yet. A natural key will be declared when one is found.* A keyless type is not found again by its properties, so a writer that must re-find a flow carries its own stable entity id (seed data does); a second create is a second node, never a merge.

Two edges join it to its ends, both with the plain identity, no properties, `tap.computing: network`, and both references, not containment (no model lists either in `CONTAINMENT_EDGES`):

| edge | sentence |
| --- | --- |
| `APPLICATION_FLOW_SOURCE__computing_core` | `<sender> APPLICATION_FLOW_SOURCE <application_flow>` |
| `APPLICATION_FLOW_DESTINATION__computing_core` | `<application_flow> APPLICATION_FLOW_DESTINATION <receiver>` |

**The names break the `<ACTION>_<OBJECT>` form on purpose.** They are George's, they name the role an end plays in the flow rather than an action it takes, and the edge descriptions say so. They are not a precedent for other edges.

**Both ends of both edges are open.** Neither edge declares `sources` or `targets`: the sender and receiver are any node (a computer, a program, a cloud plugin's resource), which is not enumerable, so the edge definition constrains nothing and `application_flow` as the other end is a convention the tests hold, not a check the grid makes.

**What "open" means in the grid today.** Core registers an edge's endpoint constraints only when it declares `sources` or `targets`; an edge that declares neither is registered as no constraint, grants nothing, and is permitted only between node types that do not declare their own edges. A type that does declare them closes its side, so `host` names both flow edges in its `OUTBOUND_EDGES` and `INBOUND_EDGES` (to and from `application_flow` only), and another plugin's type that declares its edges must do the same to send or receive a flow. A type that declares no edges (`program`, `tcp_connection`, and a cloud plugin's container type that declares none) needs nothing and must not be given declarations only to carry these edges: declaring them would close the type to every edge it does not list. Checked on 2026-10-19 against the cloud plugin that first drew these edges (its v0.8.0): task `RUNS_CONTAINER` container, container `RUNS_PROGRAM` program, program `RUNS_PROGRAM` program, container `RUNS_IMAGE` host, host `APPLICATION_FLOW_SOURCE` flow and flow `APPLICATION_FLOW_DESTINATION` program, and a container as flow sender, all pass the grid's edge validation.

**Delete rule.** An application flow does not exist without its source and destination, so it is deleted with either. The mechanism is core's compound edge (`req-grid-edge-compound`, tap 0.4.3): `application_flow` declares `COMPOUND_EDGE` with `APPLICATION_FLOW_SOURCE__computing_core` as its source role, `APPLICATION_FLOW_DESTINATION__computing_core` as its destination role, no carrier and no path, and `retires_with` both ends, so core's delete walk retires the flow when either end retires, by a plain delete or a cascade. The role names were George's before core made `<KIND>_SOURCE` / `<KIND>_DESTINATION` the rule (aws-build Q118c, 2026-11-19).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-application-flow-1 | Name And Description Only | Implemented | `application_flow` has the fields `name` and `description` and no other domain field; both are optional strings. | `tests/test_application_flow.py::TestApplicationFlow::test_it_holds_a_name_and_a_description_and_nothing_else` |
| req-computing-core-application-flow-2 | Keyless With George's Reason | Implemented | The type declares `NATURAL_KEY = KEYLESS` and the reason text of this section, verbatim; two creates with the same name are two nodes. | `::test_it_is_keyless_with_the_approved_reason`, `::test_two_flows_of_one_name_are_two_nodes` |
| req-computing-core-application-flow-3 | Source And Destination Edges | Implemented | `APPLICATION_FLOW_SOURCE__computing_core` joins a sender to a flow and `APPLICATION_FLOW_DESTINATION__computing_core` joins a flow to a receiver; neither declares `sources` or `targets`, so any node type is accepted at the open end; both carry the plain identity, no properties and `tap.computing: network`. | `::TestEdges::test_a_flow_joins_any_sender_to_any_receiver`, `::test_a_program_may_send_and_receive_a_flow_too`, `::test_the_flow_edges_are_open_at_both_ends_plain_and_not_containment` |
| req-computing-core-application-flow-4 | Icon And Display | Implemented | The type has `ENTITY_ICON = "application-flow"`, an 80x80 SVG shipped in the plugin that is a solid dark-blue (`#0B3D91`) disc with a white flow glyph and nothing outside the disc (the icon is the circle, transparent corners), and a default `tap_viz` display of shape `ellipse` with fill, border and label all `#0B3D91`. Edge styling (colour, width, arrowheads) is not declarable per edge type today: the manifest edge file has no display field and the graph panel styles every edge alike, so a layout does it. | `::TestApplicationFlow::test_it_has_an_icon_file_and_a_display` |
| req-computing-core-application-flow-5 | Registered In The Manifest | Implemented | The manifest registers the model and the two edges, and each edge slug equals its file name. | `::test_the_manifest_registers_the_type_and_the_flow_edges` |
| req-computing-core-application-flow-6 | Flow Deleted With Its Ends | Implemented | An application flow does not exist without its source and destination, so it is deleted with either: `application_flow` declares `COMPOUND_EDGE` (source and destination roles, no carrier or path, `retires_with` both ends), and retiring the sender or the receiver retires the flow and leaves the other end. | George's principle, 2026-10-19; mechanism is core's compound edge (unified-systems-com/tap PR 1268, aws-build Q119a). `tests/test_application_flow.py::TestEdges::test_the_flow_retires_with_either_end_and_leaves_the_other`, `::test_the_declaration_is_a_valid_compound_edge` |

### Host Modeling
----
RID: `req-computing-core-host`

Status: `Implemented`

A `host` is a computing environment that runs an operating system and executes programs. One durable type covers a workstation, a server, a virtual machine, a container, a CI runner and a cloud dev environment. Which of those it is is the `kind` attribute, not a separate type (computing-core#8).

#### Implementation

| field | meaning |
| --- | --- |
| `tap.computing.host_type` (dimension) | Whose numbering `stable_id` comes from: `github-runner`, `machine-id`, `assert` (an operator's own slug), `oci-digest` (a container image's manifest digest), `kubernetes-node-uid`, or a cloud provider's own instance numbering, named by its plugin; see Host types in use. Stamped on the envelope's dimensions, never the payload. |
| `stable_id` | The host's identifier, numbered by its host type: an instance id, a runner label set, the contents of `/etc/machine-id`, an operator slug. **Never the hostname.** |
| `name` | The display name, usually the hostname. |
| `kind` | One of `workstation`, `server`, `virtual_machine`, `container`, `ephemeral_runner`, `cloud_dev_environment`, `unknown`. `null` means not observed. `unknown` means someone looked and could not tell. |
| `os` | The operating system as reported (`linux`, `macOS 15.6`). It can become its own `operating_system` node later without migrating this field. |
| `ephemeral` | `true` when nothing survives between uses, as on a hosted CI runner. `null` means not observed. |

**Why one type with a `kind`, not `virtual_machine` plus `container`.** At collection time a collector often cannot tell which environment it is looking at. A hosted runner is a VM, a self-hosted runner may be bare metal, and a Codespace is a container. Four types would force the collector to guess. One type with an honest `kind`, including `unknown`, does not.

**Why `(host_type, stable_id)` is the natural key.** A host has no single global identifier. Each authority that observes it issues its own, so the key names the authority and the identifier together. The hostname is not used because operators change it and two machines can share it. One machine seen under two host types (a cloud provider's instance id and its `/etc/machine-id`) becomes two `host` nodes. Joining them is a separate assertion and is never inferred. That is the multi-observer cost, and it is accepted.

**Host types in use.** The host type is part of a host's identity, never a classification: it says whose numbering system `stable_id` comes from, and so decides whether two observations are one node. Classification ("every host in one cloud") is `tap.computing.cloud`'s job. `tap.computing.host_type` is a declared dimension, `usable_in_keys` and **open**: this table lists TAP's conventions, not a bound (ruled 2026-11-24, dimensional-reload Q4c: a closed list is always incomplete and then has to be invalidated). Two plugins that see one machine under one authority find one host by writing that authority's convention, which `key_dimensions.HOST_TYPES` spells once for every plugin. A producer whose authority is not listed uses a new value and adds a row here in the change that first uses it, with one exception: computing_core stays vendor-agnostic, so a cloud provider's own instance numbering is named and documented by that provider's plugin, in its own spec and its own constants, never here (George 2026-12-10, Q25; see [Host Group Modeling](#host-group-modeling) for his words). It replaced a plain string column whose values were not declared anywhere (unified-systems-com/tap#1355).

| host type | who issues `stable_id` | `stable_id` shape |
| --- | --- | --- |
| `github-runner` | the runner pool's label set | the label set |
| `machine-id` | the machine itself | the contents of `/etc/machine-id` |
| `assert` | an operator | the operator's own slug |
| `oci-digest` | the registry's content hash | `sha256:` and 64 lower-case hex characters, checked on write |
| `kubernetes-node-uid` | the cluster's API server, one per Node object | the Node's `metadata.uid`, as reported |
| `qualys-host` | Qualys, one per host it tracks, within one subscription | the compact JSON array `[canonical api_host, subscription label, host id]`; written by `qualys` only for a host Qualys reports with no cloud instance id (a cloud instance is keyed by its provider's own host type), and retired by it when that host later reports its instance (qualys-tap#106) |

**An image is a host of host type `oci-digest`.** There is no image type: a container image is the `host` whose host type is `oci-digest` and whose `stable_id` is the digest of the image manifest, with `kind` `container` and `name` the reference (`ghcr.io/org/app:1.2`). The same manifest in two registries is one host, because the digest is the same in both. A running container points at its image with `RUNS_IMAGE`, and an SBOM at the image with `DESCRIBES_HOST`. A record that carries a tag but no digest does not make an image host: the digest is unobserved and no value is invented for it. Which digest a producer reports (the manifest of one architecture or a multi-architecture index) is that producer's to state, and two sources reporting different kinds mint two hosts, by the multi-observer rule above. The host type vocabulary is the `tap.computing.host_type` dimension node: its description explains each conventional value, and the dimension stays open (unified-systems-com/tap#1355).

**No identity module.** #8 proposed `tap_plugin/computing_core/identity.py`, which would derive ids with `uuid5`. That proposal predates `req-grid-entity-natural-key`. Ids are now always assigned, and a collector names nodes by batch-local refs that the declared natural key resolves. So a plugin that emits a `host` declares nothing beyond the payload, and no module derives ids.

**Delete tree.** A host contains the accounts and groups its own account database defines. `CONTAINMENT_EDGES = (DEFINES_OS_USER, DEFINES_OS_GROUP)`, so retiring a host with `cascade="contained"` retires them too.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-host-1 | One Host Type | Implemented | `computing_core__host` exists with `tap.computing: host`. Its natural key is `(dimension:tap.computing.host_type, stable_id)`; the host type is required on create and fixed once written (`req-grid-entity-natural-key-30`, `-31`). A rename of `name` leaves the row findable by the generated search. | `tests/test_host_and_os_accounts.py::TestHost` |
| req-computing-core-host-2 | Kind Is Closed, Null Is Unobserved | Implemented | `kind` accepts only the seven values above or `null`. `null` (not observed) is distinct from `unknown` (observed but indeterminate). | Authorizes the model's `# noqa: DJ001  (req-computing-core-host-2)`. `tests/test_host_and_os_accounts.py::TestHost::test_kind_is_a_closed_vocabulary` |
| req-computing-core-host-3 | Host Contains Its Local Principals | Implemented | Retiring a host with `cascade="contained"` retires the `os_user` and `os_group` nodes it defines. | `tests/test_host_and_os_accounts.py::TestEdges::test_a_host_retires_its_accounts_and_groups` |
| req-computing-core-host-4 | Image Host Type | Implemented | A host whose `tap.computing.host_type` is `oci-digest` has a `stable_id` of `sha256:` followed by 64 lower-case hex characters; any other shape (a tag, upper case, a short or long digest, an empty value) is refused. A host of any other type is not checked; the check reads the host type from the dimensions the host is written with. | `tests/test_host_and_os_accounts.py::TestImageHost` |

A host's memberships in host groups are `MEMBER_OF_HOST_GROUP` references, declared in `host`'s `OUTBOUND_EDGES` beside the edge file and kept out of `CONTAINMENT_EDGES` ([Host Group Modeling](#host-group-modeling)).

#### Not Yet Built

These are from #8 and stay open there: `OWNS_HOST` (it was drawn from the retired `user`, so it would now come from `identity_core__human`, which is a cross-plugin question), `HOLDS_PRIVATE_KEY` (`host` -> `private_key`), and `KEY_PAIR`. Collectors must also avoid the node explosion #8 warns about: a hosted runner is one `host` per label set, not one per job.

### Image Index Modeling
----
RID: `req-computing-core-image-index`

Status: `Implemented`

A multi-platform image is published as an image index (an OCI image index or a Docker manifest list): one digest that lists a manifest per platform, each with its own digest. A runtime pulls by the index digest and reports it as the image it runs; a scanner analyzes one platform image and reports its findings on the platform digest. Both are image hosts (host type `oci-digest`, keyed by digest), but different nodes, so without a link the path from what runs to what was found on it stops at the index (ANCHORE-2, George's field report, 2026-12-13). George ruled D2 the same day: an equal digest is the same image and needs nothing; an index-to-platform link needs evidence, and it is a neutral computing_core edge that every reader can follow.

#### Implementation

**One edge.** `INDEXES_PLATFORM_IMAGE__computing_core`: `<host: the index> INDEXES_PLATFORM_IMAGE <host: the platform image>`. The index lists that platform image's manifest.

- **Written only from evidence.** The writer is whoever holds the listing: today Anchore, from the `parent_digest` it reports on an image it analyzed; later a registry or index reader. Nothing infers the link from names, tags or timing.
- **An equal digest needs no edge.** Two observers that report the same digest already write one host node.
- **A reference, not containment.** A platform image outlives any one index, and several indexes (two tags' manifest lists, a rebuilt index) may list it. Retiring either end leaves the other; the edge ends with either.
- **No properties yet.** The platform (os, architecture, variant) is a fact about the listing, but the first writer does not observe it; a property is added when a source fills it.
- Both ends are declared as `host`; the grid cannot require a host type of an edge's end (as for `TAGS_IMAGE` and `RUNS_IMAGE`), so a writer draws it between image hosts only.

**How a reader follows it.** What runs an image reaches it by `RUNS_IMAGE`; findings sit on the image host they were found on. Where the image run is an index, the reader also follows `INDEXES_PLATFORM_IMAGE` from that index to its platform images, to reach the findings on them.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-image-index-1 | Indexes Platform Image | Implemented | `INDEXES_PLATFORM_IMAGE` connects a `host` to a `host`, takes no property, and is refused between other types. | `tests/test_image_index.py` |
| req-computing-core-image-index-2 | Many To Many | Implemented | One index may list several platform images, and one platform image may be listed by several indexes. | `tests/test_image_index.py` |
| req-computing-core-image-index-3 | Neither End Contains The Other | Implemented | Retiring the index with `cascade="contained"` leaves its platform images live, and retiring a platform image leaves the index live. | `tests/test_image_index.py` |

### Host Group Modeling
----
RID: `req-computing-core-host-group`

Status: `Implemented`

A `host_group` is a named set of hosts that some authority keeps together, such as a provider's scaling group or the hosts an operator groups together. A host joins a group by `MEMBER_OF_HOST_GROUP`. It lets a consumer address a set of hosts as one thing, for example a vulnerability-reporting profile that applies to a whole group.

Ruled by George 2026-12-10, on the stackarmor_vdr critical path (source: tap-sessions handoffs `2026-12-10-stackarmor-vdr/RULING.md`):

- Q6: George chose option b of atc2's Q6 ("computing_core gains a generic host group node with a membership edge; …"; the quoted words are the first clause of atc2's option text). Q12, Q15 and Q20 of the same ruling say how one cloud plugin fills groups and how it keys them; they are recorded in that plugin's spec, not here.
- Q25, verbatim: "Q25 computing core stays aws agnostic, forever, generic groups can go in there, but nothnig related to aws. full stop. rip out anything that was accidentally put in, put it in aws core." In atc2's reading, this covers every vendor-specific group type, host type, builder and shape check, so computing_core keeps only the generic node, its open group-type dimension, the membership edge and the search index. The two group types, their id builders and their shape checks that computing_core 0.13.x carried were removed in 0.14.0.

#### Implementation

| field | meaning |
| --- | --- |
| `tap.computing.host_group_type` (dimension) | Whose numbering `stable_id` comes from; see Host group types. Stamped on the envelope's dimensions, never the payload, and fixed once written. |
| `stable_id` | The group's identifier, numbered by the group type's own authority. **Never the display name**, which two groups can share. Unbounded text, never truncated. |
| `name` | The display name, as the group type's own authority gives it. Unbounded text. |

`host` has no description field, so `host_group` has none either.

**Identity.** `NATURAL_KEY = (dimension:tap.computing.host_group_type, stable_id)`, the same mechanism `host` uses with `tap.computing.host_type` (form 3, unified-systems-com/tap#1355). One group seen under two group types is two nodes; joining them would be a separate assertion.

**Host group types.** `tap.computing.host_group_type` is a declared dimension, `usable_in_keys` and **open** (open lists with conventions, dimensional-reload Q4c). computing_core names **no** group type and checks no `stable_id` shape: it stays vendor-agnostic (Q25). The plugin that writes a group type names it, documents its `stable_id` and `name` in its own spec, spells it in its own constants, and builds and checks the id before it writes. A group type computing_core has never heard of is accepted as written. The model's help text names no group type, so a group type documented elsewhere never needs a migration here.

**Lengths.** No vendor length is assumed (owner ruling on vendor lengths). `stable_id` and `name` are unbounded text columns, never cut: a group type's authority sets how long its identifiers run, and computing_core assumes no length for any of them. The natural-key machinery needs no bound, but core's default search index is a btree, whose entries are capped at about 2704 bytes, and an id in multi-byte characters can pass that. So the model declares the search index itself, under core's own name (`nk_computing_core__host_group`, which core then does not generate), as a **hash** index on `stable_id`: it has no entry-size cap and serves the equality lookup the key search makes, as core's own hash index on the spine's `natural_key` does. Only the display projection the grid copies to `Entity.name` (255) is clamped, through core's `clamp_to_fields` (`req-grid-node-display`); identity reads `stable_id`, which is kept whole.

**Membership.**

| edge | sentence | kind |
| --- | --- | --- |
| `MEMBER_OF_HOST_GROUP__computing_core` | `<host> MEMBER_OF_HOST_GROUP <host_group>` | reference, no properties (a closed, empty property schema), no identity discriminators |

The direction (member -> group) matches `MEMBER_OF_GROUP` (`os_user` -> `os_group`). A host may be in several groups, and a group holds many hosts. It is not containment: retiring a group ends its memberships and leaves its hosts, and retiring a host leaves its groups. The endpoint rules are declared on both models (`OUTBOUND_EDGES` on `host`, `INBOUND_EDGES` on `host_group`) as well as in the edge file.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-host-group-1 | One Host Group Type, Keyed Like Host | Implemented | `computing_core__host_group` exists with `tap.computing: host`. Its natural key is `(dimension:tap.computing.host_group_type, stable_id)`; both are required on create, and the same group type and `stable_id` resolve to one node, across a rename of `name`. The same `stable_id` under another group type is another node. | Ruled by George 2026-12-10 (Q6b). `tests/test_host_group.py::TestHostGroupIdentity` |
| req-computing-core-host-group-2 | The Group Type Is Open | Implemented | The seed declares `tap.computing.host_group_type` with a fixed id, `usable_in_keys` and with no `values`, and its description names no group type. `key_dimensions` defines no group-type constant, and `host_group` defines no `stable_id` check: any group type is accepted, and its `stable_id` is stored as written. | Ruled by George 2026-12-10 (Q6b; vendor-agnostic, Q25). `tests/test_host_group.py::TestTheGroupTypeIsOpen`, `tests/test_dimension_seed.py::TestIdentityDimensions` |
| req-computing-core-host-group-3 | Withdrawn: Documented Group-Type Shapes | Deprecated | Withdrawn 2026-12-10 (George, Q25): computing_core documents no group type, so it fixes no group type's `stable_id` shape. The two conventions this ACID held, their id builders and their write-time checks left computing_core in 0.14.0; the plugin that writes a group type now states its shape in its own spec. The generic part this ACID also held (ids stored whole, the hash index) is `-7`. The id is retired, not reused. | Replaced by `-2` and `-7`. |
| req-computing-core-host-group-4 | Membership Is A Reference | Implemented | `MEMBER_OF_HOST_GROUP` connects only `host` -> `host_group`, carries no properties (any property is refused), and declares no identity discriminators. A host may be in several groups. Retiring a group ends its memberships and leaves its hosts; retiring a host leaves its groups. | Ruled by George 2026-12-10 (Q6b). `tests/test_host_group.py::TestMembership` |
| req-computing-core-host-group-5 | Withdrawn: One Group Type's Key | Deprecated | Withdrawn 2026-12-10 (George, Q25): it fixed the key of one provider's scaling-group type, which is that provider's plugin's requirement, not computing_core's. The id is retired, not reused. | Moved to the writing plugin's spec. |
| req-computing-core-host-group-6 | Withdrawn: Re-Keyed Groups Not Migrated | Deprecated | Withdrawn 2026-12-10 (George, Q25): it recorded how one provider's re-keyed groups are handled, which is that provider's plugin's requirement. Migration `0004_host_group_stable_id_help` stays as shipped (a help-text change only); `0005_host_group_generic_help` supersedes its wording (`-8`). The id is retired, not reused. | Moved to the writing plugin's spec. |
| req-computing-core-host-group-7 | Identifiers Stored Whole | Implemented | `stable_id` and `name` are unbounded text, never cut: a `stable_id` of more than 2704 bytes is stored and found again by its natural key, because the declared search index `nk_computing_core__host_group` is a hash index, not a btree. Only the `Entity.name` projection is clamped. | Split from `-3` on its withdrawal (Q25). `tests/test_host_group.py::TestIdentifiersStoredWhole` |
| req-computing-core-host-group-8 | Help Text Names No Group Type | Implemented | The `stable_id` and `name` help text on `hostgroup` and `historicalhostgroup` names no group type and no vendor. Migration `0005_host_group_generic_help` changes only that help text (four `AlterField`s, no data operation) and depends only on `0004_host_group_stable_id_help`, so it adds no `tap_grid` floor. The shipped migrations `0001`-`0004` are not edited. | George 2026-12-10, Q25. `tests/test_host_group.py::TestGenericHelpText` |

### Container Image Facts
----
RID: `req-computing-core-image-facts`

Status: `Implemented`

A container image is a `host` keyed by its digest (`req-computing-core-host`). Some facts are true of an image whoever looks at it: what architecture it was built for, how big it is, how many layers it has, when it was built. More than one collector can observe them (a registry, a scanner, a build), so they belong on the generic node and not on any one collector's type. Ruled by the maintainer 2026-11-11.

#### Implementation

Four nullable fields on `host`, none part of its identity:

| field | meaning |
| --- | --- |
| `architecture` | The CPU architecture as reported (`amd64`, `arm64`), up to 32 characters. For an image host, the architecture the image was built for. It applies to any host: a machine has one too. |
| `image_size_bytes` | For an image host, the image's size in bytes as the observer reports it. Observers differ on whether that is compressed or unpacked; the field holds what was reported and does not say which. |
| `image_layer_count` | For an image host, how many layers it has. |
| `image_built_at` | For an image host, when it was built, by its own configuration: an RFC 3339 date-time with a zone. |

Null means not observed, and for the three `image_` fields also "not an image". Nothing refuses them on a host of another type: the grid has no field rule that depends on another field's value, and a wrong value there is a producer's defect, not a state this spec defines.

An image's operating system stays in `host.os`, and its name in `host.name`. An image's many tags are not fields: see `req-computing-core-image-tag`.

**Two observers.** These are plain fields, so the last writer wins. A producer that does not want to replace another's value reads the host and sends only the fields it lacks; the grid has no write that yields to a held value (`unified-systems-com/tap#1172`).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-image-facts-1 | Held On The Host | Implemented | A `host` accepts `architecture`, `image_size_bytes`, `image_layer_count` and `image_built_at`, and each is null until written. | `tests/test_image_facts.py::TestImageFactsOnTheHost` |
| req-computing-core-image-facts-2 | Outside The Key | Implemented | `host`'s natural key is still `(tap.computing.host_type, stable_id)`. | |
| req-computing-core-image-facts-3 | Bounded And Shaped | Implemented | An architecture over 32 characters or not a string, a negative size or layer count, a layer count over 2147483647, and a build time that is not an RFC 3339 date-time with a zone, as a string or as a datetime with no zone, are refused. | |

### Image Tag Modeling
----
RID: `req-computing-core-image-tag`

Status: `Implemented`

A tag is a name in a registry (`ghcr.io/org/app:1.2`) that points at an image and can be moved to another. It is not the image, and it is not a field of the image: one image has many tags, and one tag has pointed at many images. So it is a node of its own. It is generic: a registry, a scanner and a deployment all speak of tags.

#### Implementation

`image_tag`, natural key `(registry, repository, tag)`: `registry` is the registry's host and port (`ghcr.io`, `registry.example:5000`), `repository` is the path within it (`org/app`), and `tag` is the tag name (`1.2`). The registry and repository are stored in Docker's canonical form (below). The tag is kept as written. `registry` and `repository` hold up to 255 characters, counted in canonical form. `tag` holds up to 128, the limit the OCI distribution specification sets for a tag. A tag's name is its canonical reference, `registry/repository:tag`. Dimension `tap.computing: runtime`. The key holds no digest, because a tag is the same tag after it moves.

**Short Docker Hub references are expanded (`-6`).** Docker lets a reference leave out what Docker Hub supplies. `nginx:1.25` means `docker.io/library/nginx:1.25`, and `myorg/app:2` means `docker.io/myorg/app:2`. Writers do not all write a tag the same way. A container platform can report the reference its task or pod definition wrote, and Anchore reports the expanded form. If each writer's spelling were kept, one tag would become two nodes, and the image the platform runs would never meet the tag a scanner wrote for it. So a tag is keyed by the reference Docker would pull, which joins every writer's tags. The ruling puts this rule in computing_core so that it applies to every writer, and not in one collector. Ruled by the maintainer 2026-11-20 (computing-core-tap#88). The rules are Docker's own, from `splitDockerDomain` in distribution/reference v0.6.0 (`normalize.go`), the grammar that `docker pull` and containerd read:

- A writer sends the parts as written. `registry` is `""` when the reference named no host. The registry and repository are joined and split again by Docker's rule, so a writer that put the whole name in `repository` gets the same key as one that split it.
- The first `/`-separated component is a registry host only when it contains `.` or `:`, is `localhost`, or contains an upper-case letter. A repository path is lower-case, so an upper-case component can only be a host. Any other first component belongs to the repository, and the registry is `docker.io`.
- `index.docker.io` (Docker Hub's legacy name in `normalize.go`) and `registry-1.docker.io` (the host Docker Hub's registry API is served from, `DefaultRegistryHost` in moby/moby `daemon/pkg/registry/config.go`) are both `docker.io`. Docker's reference grammar does not fold the second name. It still names the same registry, so a writer that reports the API host joins too.
- On `docker.io`, a one-component repository is an official image under `library/`. No other registry gets the prefix: `localhost:5000/app` stays `app`.
- A missing tag stays missing: no `latest` is added, so a reference with no tag still makes no `image_tag`. A digest is not part of the key and is never touched. Case is kept as written, as Docker keeps it.
- Where it runs: `ImageTag.normalize_natural_key`, core's natural-key hook (tap#1265, tap `req-grid-entity-natural-key-26`/`-27`, in tap 0.4.6). The rule spans two key entries, so it cannot be a field's `to_python` (`req-grid-entity-natural-key-19`). Core applies the hook wherever it resolves a key: the identity lock key, the importer's index of the batch's own nodes, `find_existing` and `find_by_natural_key`, keys that arrive only as references (edge endpoints, removal targets), and, through core's default `prepare_for_write`, the row's own fields before they are validated and compared with the stored row. So a short spelling finds the canonical row; the stored row, its name and its spine key are all canonical; the column limits are checked against what will be stored; and a re-import in the short spelling of a tag stored canonically changes nothing (computing-core-tap#93). ImageTag has no `find_existing`, `full_validate` or `save` override. The rule is in `tap_plugin/computing_core/image_reference.py`, which imports nothing, and writers never import it.
- Because the lock and the batch index read the normalised key, two writers that send different spellings of one new tag at the same moment lock on one key and make one row, and one batch that holds both spellings names one object twice, which the importer refuses as it refuses any repeated identity.

**One edge.** `TAGS_IMAGE__computing_core`: `<image_tag> TAGS_IMAGE <host>`. An observer saw this tag on that image. A reference, not containment, with the plain identity: one edge per tag and image.

- It does not say the tag points there now. A tag that has moved keeps the edge to each image it was seen on.
- One optional property, `detected_at`: when the observer says it saw the tag on this image, an RFC 3339 date-time with a zone; any other string is refused. Of two edges from one tag the later is the more recent sighting. It is still not a claim about now; which image a tag names today is the registry's to answer.
- No other property is accepted.
- The target is declared as `host`, not as an image host: the grid cannot require a host type of an edge's end, so a `TAGS_IMAGE` to a host of another type is not refused. `RUNS_IMAGE` has the same limit. A producer draws it only to a host of type `oci-digest`.
- `detected_at` is checked for the shape of a date-time with a zone, by the pattern this plugin uses for its other timestamps; a value of that shape that names no real instant (a 99th month) is not caught.

**What is not modelled.** The registry and the repository are not nodes; they are parts of the tag's key. A reference by digest (`app@sha256:...`) is not a tag and makes no `image_tag`: it names the image host directly.

**Delete tree.** Neither end contains the other. Retiring a tag leaves the image, and retiring an image leaves its tags; the edge between them ends with either.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-image-tag-1 | Keyed By Registry, Repository And Tag | Implemented | `computing_core__image_tag` declares `NATURAL_KEY = (registry, repository, tag)`. Each part is required and bounded. The repository and tag must not be empty. An empty registry means the reference named none (`-6`). The same tag name in two repositories is two nodes. | `tests/test_image_facts.py::TestImageTag` |
| req-computing-core-image-tag-2 | Named By Its Reference | Implemented | Its display name is the canonical `registry/repository:tag`, it carries `tap.computing: runtime`, and its icon is shipped. | |
| req-computing-core-image-tag-3 | Tags Image | Implemented | `TAGS_IMAGE` connects an `image_tag` to a `host`, takes an optional `detected_at` and no other property, and is refused the other way round. | `::TestTagsImage` |
| req-computing-core-image-tag-4 | A Moved Tag Keeps Its History | Implemented | One tag may have `TAGS_IMAGE` to more than one image host. | |
| req-computing-core-image-tag-5 | Neither End Contains The Other | Implemented | Retiring a tag with `cascade="contained"` leaves the image live, and retiring the image leaves the tag live. | |
| req-computing-core-image-tag-6 | Docker Hub References Expanded | Implemented | The registry and repository are stored, named and searched in Docker's canonical form. A writer gives `""` when the reference names no registry, and the registry becomes `docker.io`. The first path component is a host only with a `.`, a `:`, as `localhost`, or with an upper-case letter. `index.docker.io` and `registry-1.docker.io` become `docker.io`. On `docker.io` alone, a one-component repository gains `library/`. The tag is kept as written, and no `latest` is added. An already-canonical reference is unchanged. Every spelling of one tag finds the one row, and two writers' spellings imported in turn make one node. A re-import in the other spelling is unchanged: one history row, version 1. | Ruled 2026-11-20, computing-core-tap#88; moved onto core's hook, computing-core-tap#93. `tests/test_image_facts.py::TestCanonicalRepository`, `::TestDockerHubTagsJoin`. |

### Container Registry Modeling
----
RID: `req-computing-core-registry`

Status: `Proposed`

A container registry holds repositories, a repository holds manifests (and so images), and a tag names an image inside one repository. Today computing_core models the image and the tag, but not the registry that holds them. A registry collector has nowhere to put "this repository holds that image" or "this tag points at that index today". This section adds the registry-side vocabulary, generic to any OCI distribution registry, so vendor plugins (ECR, Harbor, GHCR) can bridge to it the way they already bridge to `host`.

#### Implementation

**Four node-side types and three edges, all additive.**

- `container_registry`: natural key `(registry)`, the canonical registry host and port, normalised by the same rule as `image_tag` (`docker.io` for Docker Hub, including `registry-1.docker.io` and `index.docker.io`). No fields in this first cut.
- `container_repository`: natural key `(registry, repository)`, both in the canonical form of `image_tag`. Dimension `tap.computing: runtime`. Its only field is `tag_immutable` (below).
- `CONTAINS_REPOSITORY`: `<container_registry> CONTAINS_REPOSITORY <container_repository>`. Containment: a repository's key names its registry, so the repository retires with it.
- `STORES_IMAGE`: `<container_repository> STORES_IMAGE <host>`. The repository holds a manifest for that image host, of host type `oci-digest`. A reference, not containment: an image outlives any repository that held it. One optional property, `pushed_at`, an RFC 3339 date-time with a zone.
- `RESOLVES_TO_IMAGE`: `<image_tag> RESOLVES_TO_IMAGE <host>`. The registry answers, as of the observation, that this tag currently resolves to this digest. The target is a host of type `oci-digest` and may be an image index or a platform image (see the naming note below). One required property, `observed_at`, an RFC 3339 date-time with a zone: the time the registry was asked. The edge holds only the live pointer and its own move history; no other observation is written to it.

**`tag_immutable` on `container_repository` (`-3`).** An optional boolean. `true` means the registry refuses to move a tag that exists; `false` means it allows it; `null` or absent means unknown. Only a plugin that knows the registry's setting writes it (a vendor plugin such as ECR or Harbor, which exposes the setting through its own API). It is never inferred from a tag's history. A reader that needs a tag-to-digest mapping to be trustworthy checks for `true` and treats any other value as not established. Core checks the value's type and nothing else; it names no vendor.

**The current-tag edge is `RESOLVES_TO_IMAGE` (`-5`, `-6`).** The name was chosen for what the registry answers, and to keep it apart from `TAGS_IMAGE`:

- `TAGS_IMAGE` means an observer saw this tag on that image at some time (`detected_at`). It is a record of sightings, and a moved tag keeps every edge.
- `RESOLVES_TO_IMAGE` means the registry says what the tag points at now (`observed_at`). It is the answer to "what does this tag name today", so it moves when the registry's answer changes.
- `RESOLVES` names a lookup, which is what the registry performs on a tag. `IS` would have been ambiguous: an index is not the platform image the tag is "about", and the probe showed that a tag can point at an index. The target is therefore a host of type `oci-digest`, not an image of one platform.

The probe that settled the target: an anonymous HEAD on a public Docker Hub tag (`library/alpine:3.20`) returns `Docker-Content-Digest` for an OCI image index, not for a platform image. So a current-tag edge written from that answer lands on the index. A reader reaches the platform images from there by `INDEXES_PLATFORM_IMAGE` (`req-computing-core-image-index`).

**One live target per tag (`-5`).** A tag resolves to one digest at a time. The grid's edge identity here is the source alone, so a second `RESOLVES_TO_IMAGE` from the same tag means the tag moved. The writer retires the previous edge when it writes the new one, so the history system keeps the old target and its end time. If the grid cannot enforce "at most one live edge from a source" on this identity, that is an open platform question, to be settled at implementation. Until then the writer is the enforcement, and a test covers the move.

**Newest observation wins (`-9`).** A registry read can arrive late or out of order, so a writer compares `observed_at` before it moves the live pointer. Two writers may read the same live edge at once, so the comparison and the move are one conditional write: the writer retires the live edge and writes the new one only if, at the moment of writing, the live edge's `observed_at` is earlier than the candidate's. The condition is evaluated against the live edge as it is at write time, keyed by source and edge type, and not against the value the writer read earlier: a comparison with an earlier read is the race itself. So if a newer observation has already gone live, an older one cannot replace it, whichever writer commits first. If the grid cannot express a conditional write on the live edge's `observed_at`, that is an open implementation question. It is one write, and there is no retry: a writer that loses the race does not try again. It records its observation as a `TAGS_IMAGE` sighting, the same as an older observation, and logs that it lost. A newer observation that loses the race therefore waits for the next collector run, which reads the registry again and moves the live pointer then. Until that run the live pointer may lag behind a newer observation; no older digest is ever written over a newer one. Without the atomic write, a later write can lose to an earlier one and leave a stale digest live.


- A later `observed_at` than the live edge's retires the live edge and writes the new one, as in `-5`, in the conditional write above.
- An earlier `observed_at` does not touch `RESOLVES_TO_IMAGE`. The observation is still a sighting, so it is written as `TAGS_IMAGE` from the tag to that digest's host, with its own `detected_at`. `TAGS_IMAGE` is the record of sightings, and it is where an older observation belongs.
- An equal `observed_at` with the same digest changes nothing.
- An equal `observed_at` with a different digest keeps the live edge, and the writer logs the conflict, naming both digests and the observation time. It does not drop the conflicting observation silently, and it does not record it as a live edge. A reader can find the conflict in the writer's log. The conflicting observation is also written as `TAGS_IMAGE`, so the sighting is kept on the grid as well as in the log.

**Only evidence writes `STORES_IMAGE` (`-4`, `-7`).** The OCI distribution specification has no catalog that lists every repository and manifest. Its `GET /v2/_catalog` answers `401` to an anonymous read (probe, `registry-1.docker.io`), and its tag listing covers tags only. So an untagged manifest is reachable only by its digest, or by the referrers API. `STORES_IMAGE` is written when a writer has fetched the manifest from that repository, and never from a listing it cannot enumerate. Nothing infers it from a tag or from a name.

**Names are not registries (`-1`).** `container_registry` is the registry host. A registry under another name (a mirror, a proxy) is a different registry node, unless the writer records the canonical name it was given. The registry keeps no vendor name in its key.

**Breaking changes.** None. Every type and edge here is new, and no existing key, edge or field changes. `image_tag` keeps its key `(registry, repository, tag)`, and `TAGS_IMAGE` keeps its meaning. A `container_repository` joins `image_tag` by the same canonical registry and repository, so the existing tags need no rewrite.

**What is deferred to later waves.** `running_container` (keyed `(host, container id)`, `RUNS_IMAGE` to the image host), `BUILT_FROM_IMAGE` with an evidence property (stated, provenance, layer-inferred), the image source and revision fields, `image_layer` with `HAS_LAYER`, and attestations and referrers. Each is its own requirement when it is specced. `BUILT_FROM_IMAGE` targets the image host only; a base named without a digest is held as a field until it resolves.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-registry-1 | Registry Keyed By Canonical Host | Proposed | `container_registry` declares `NATURAL_KEY = (registry)`, normalised as `image_tag`'s registry is; `index.docker.io` and `registry-1.docker.io` become `docker.io`. | |
| req-computing-core-registry-2 | Repository Keyed And Contained | Proposed | `container_repository` declares `NATURAL_KEY = (registry, repository)` in canonical form. `CONTAINS_REPOSITORY` connects a registry to its repositories and retires with the registry. | |
| req-computing-core-registry-3 | Immutability Is Optional And Unknown By Default | Proposed | `tag_immutable` accepts `true`, `false` or null; an absent value is unknown; core writes nothing and infers nothing from it. | |
| req-computing-core-registry-4 | Stores Image By Evidence | Proposed | `STORES_IMAGE` connects a `container_repository` to a host, takes an optional RFC 3339 `pushed_at` and no other property, and is refused between other types. A reference: retiring either end leaves the other. | |
| req-computing-core-registry-5 | Resolves To Image Is A Current Pointer | Proposed | `RESOLVES_TO_IMAGE` connects an `image_tag` to a host, takes a required RFC 3339 `observed_at` and no other property. A tag has at most one live `RESOLVES_TO_IMAGE`; a move retires the old edge, and the history keeps it. | Platform support for "at most one per source" is an open implementation question. |
| req-computing-core-registry-6 | Resolves To An Index | Proposed | `RESOLVES_TO_IMAGE` may target a host whose digest is an image index, as the anonymous probe of a multi-arch Docker Hub tag returned. | Evidence: anonymous HEAD on a public tag, 2026-12-23. |
| req-computing-core-registry-7 | Stores Image Is Never Enumerated | Proposed | No core writer or check creates `STORES_IMAGE` from a listing the registry gives without a fetch by digest or tag. The catalog endpoint is not used. | Evidence: anonymous `_catalog` returns 401 on a public registry. |
| req-computing-core-registry-9 | Newest Observation Wins | Proposed | A writer moves the live `RESOLVES_TO_IMAGE` only for a later `observed_at`. An earlier one is written as `TAGS_IMAGE` with its own `detected_at`. An equal `observed_at` with a different digest keeps the live edge and logs the conflict, naming both digests. The test covers a late, an earlier and a conflicting observation, and two concurrent writers racing on one tag, where exactly one live edge remains (the winner's) and the loser's sighting is recorded as `TAGS_IMAGE` and logged. | Added after the round 1 AI review (Codex, medium): an out-of-order read could replace a newer digest. |
| req-computing-core-registry-8 | Additive Only | Proposed | The new types and edges change no existing key, field, edge or meaning, and `image_tag` keeps its key. | Checked against v0.16.4. |

### Kubernetes Runtime Placement
----
RID: `req-computing-core-kubernetes`

Status: `In Development`

Where a container runs in a Kubernetes cluster: the cluster, its namespaces, its nodes, the pods placed on them and the containers each pod runs, down to the image. This is the first Kubernetes vocabulary on the grid and a deliberately small one. It holds what the first producer reports (an inventory of namespaces, nodes, pods and containers with the image each container runs) and nothing else. Workload controllers (a Deployment, a ReplicaSet, a Job), Services, RBAC, network policy, volumes and secrets are not modelled here.

#### Implementation

**Five types.** Each is a Kubernetes object, keyed by what Kubernetes itself uses to tell two of them apart.

| type | natural key | other fields |
| --- | --- | --- |
| `kubernetes_cluster` | `(tap.computing.kubernetes_cluster_type, stable_id)` | `name` |
| `kubernetes_namespace` | `(uid)` | `name`, `labels` |
| `kubernetes_pod` | `(uid)` | `name`, `labels` |
| `kubernetes_node` | `(uid)` | `name`, `labels`, `kernel_version`, `kubernetes_version`, `kubelet_version`, `kube_proxy_version`, `container_runtime_version`, `architecture` |
| `kubernetes_container` | `(pod_uid, name)` | `container_id`, `image_reference` |

**The cluster is keyed like a host, and for the same reason.** Kubernetes has no cluster identifier of its own. The field's convention is the uid of the `kube-system` namespace: OpenTelemetry's `k8s.cluster.uid`, Cartography's cluster id and the multicluster ClusterProperty proposal (KEP-2149) all use it, and it is the one identifier a reader of the cluster's API can always derive. An inventory fed by an agent carries it only when `kube-system` is among the namespaces it reports; otherwise it has just the name an operator configured on the agent, which is typed by hand, can change, and is not guaranteed unique. So the key names the authority and the identifier together, `(kubernetes_cluster_type, stable_id)`, with these cluster types:

| cluster type | who issues `stable_id` | `stable_id` shape |
| --- | --- | --- |
| `kube-system-uid` | the cluster's API server | the `metadata.uid` of the namespace named `kube-system` |
| `assert` | an operator | the operator's own name for the cluster |
| `anchore-inventory` | one Anchore instance and account | a compact JSON array of that scanner's key and the cluster name configured on its inventory agent |

`tap.computing.kubernetes_cluster_type` is a declared dimension, `usable_in_keys` and open, as a host's type is: this table is the record of the conventions, and a new value is added here in the change that first uses it. A producer uses `kube-system-uid` whenever it can see that namespace. When it cannot, it must not key the cluster by a bare name under a cluster type other producers share: two installations can each have a cluster called `prod`, and they would become one node. `assert` is for a name an operator vouches is unique on this grid. A collector that has only a name its own source configured scopes it to that source, as `anchore-inventory` does. One cluster seen under two cluster types is two nodes, joined only by a separate assertion and never inferred, which is the multi-observer cost `host` already accepts. `name` is the display name under any cluster type.

**A namespace, a pod and a node are keyed by the uid Kubernetes assigned, and by nothing else.** Kubernetes gives every object a uid that is distinct over the whole lifetime of its cluster, and an object deleted and created again under the same name gets a new one, so the uid is identity and the name is not. The cluster is deliberately not part of these keys: a cluster first seen under `assert` and later under `kube-system-uid` would otherwise re-key every namespace and pod beneath it. The cost is that Kubernetes guarantees a uid unique only within one cluster. Uids are random 128-bit values, so two clusters issuing the same one is not a case this cut defends against; that is stated here so it is a choice and not an oversight. A node replaced under the same name is a new Node object with a new uid.

**A container is keyed by its pod and its name, not by the runtime's container id.** Container names are unique within a pod across every container type, so `(pod_uid, name)` names one container for the pod's whole life. The runtime's id (`containerd://` and hex) does not: it is empty until the container is created and a restart issues a new one. It is stored as `container_id`, null until observed, and may change on one node. `pod_uid` and the pod a container's `RUNS_CONTAINER` edge comes from are the same fact stated twice, as an `os_user`'s host columns and its `DEFINES_OS_USER` edge are; the grid does not check that they agree, so a producer must draw the edge from the pod whose uid it wrote. `image_reference` is the reference the container was started from; many tags name one digest, so the image edge alone does not say which was used.

**A node is a Kubernetes object, and its machine is a host.** `kubernetes_node` is the cluster's record: uid, name, labels and the versions the kubelet reports, each null until observed. The machine is a `host` of host type `kubernetes-node-uid` (`req-computing-core-host`, Host types in use), linked by `BACKED_BY_HOST`. The operating system belongs on the host (`host.os`) and is not repeated on the node. That keeps `host` generic, and leaves the machine free to be described under other host types as well.

**A container is not a host row.** It draws the existing `RUNS_IMAGE` straight to its image host, as a container a cloud plugin collects does. Whether a running container should also have a `host` row of its own is open question 1.

`labels` is the object's label map as reported; null is unobserved and `{}` is an object with no labels.

`annotations`, on a namespace, a node and a pod, is the object's annotation map with the same three states. That decision was made 2026-11-11: what an upstream reports is kept, and annotations say who owns a thing and how it is run. The earlier cut stored none because one kind of annotation is dangerous: `kubectl apply` records the whole applied object in `kubectl.kubernetes.io/last-applied-configuration`, and for a pod that can hold environment variables with secret values written inline. So that key is never stored. It is on a short named list in this plugin (`MANIFEST_ANNOTATION_KEYS`), and a write whose annotation map carries a listed key is refused whole, on create and on update. The check is the model's whole-record validation, which the grid runs on every save, and the grid refuses a save that does not come through its service layer. It is not a database constraint: a bulk or queryset update skips it, as it skips every other validation on the grid, and no grid write path uses one. The refusal names the key and never the value. A producer therefore leaves listed keys out before it writes, and says which it left out. Beyond the list this plugin cannot tell a harmless annotation from a dangerous one and does not try: an operator can put a secret in any annotation, and who can read the field is the grid's read authorization. A cluster and a container have no annotations of their own in this vocabulary.

**Edges.** One relationship each, no properties, `tap.computing: runtime`. The namespace, pod, node and container each declare the edges they may receive, so the grid refuses any other. The cluster declares none: nothing points at a cluster in this cut, and an empty declaration would refuse every inbound edge, including a later link from a cloud provider's own cluster record. Until the grid enforces an edge's declared targets on a type that declares none (`unified-systems-com/tap#397`), an edge wrongly aimed at a cluster is accepted; that was run and observed, not assumed.

| edge | from → to | kind | meaning |
| --- | --- | --- | --- |
| `CONTAINS_NAMESPACE` | cluster → namespace | reference | The namespace is in this cluster. Not containment: see below. |
| `CONTAINS_POD` | namespace → pod | containment | The pod exists only in its namespace. |
| `RUNS_CONTAINER` | pod → container | containment | The container exists only as part of its pod. |
| `REGISTERS_NODE` | cluster → node | reference | The Node object is registered with this cluster. Not containment: see below. |
| `SCHEDULED_ON_NODE` | pod → node | reference | The pod was placed on this node. A pod not yet placed has no such edge. |
| `BACKED_BY_HOST` | node → host (`kubernetes-node-uid`) | reference | The machine the node's kubelet runs on. It outlives its registration with a cluster. |

A container reaches its image by the existing `RUNS_IMAGE`, whose source is open.

**Why nothing is contained by the cluster.** One cluster can be two cluster nodes, seen under two cluster types or by two observers, and a namespace or a node is keyed by its uid alone, so both cluster nodes hold the same children. The grid retires a node with two containing parents along with the first parent that cascades. Were the cluster's edges containment, retiring one cluster node (a stale `assert` node once the `kube-system-uid` one exists) would retire every namespace and pod the other still holds; that was run and observed before this was changed. So the cluster's two edges are references: retiring a cluster ends them and retires nothing beneath it, and namespaces and Node objects retire on their own evidence. Below the cluster there is one parent each (a pod has one namespace, a container one pod), so `CONTAINS_POD` and `RUNS_CONTAINER` are containment: retiring a namespace with `cascade="contained"` retires its pods and their containers.

**What this cut leaves out, on purpose.** Init and ephemeral containers are not told apart from ordinary ones. No edge carries when the relationship was observed; the grid's own history and provenance answer that. Which digest a producer reports for a container's image (one platform's manifest or a multi-platform index) is that producer's to state, as `req-computing-core-host` already says.

**Build state.** The five models, six edge definitions, migration `0014` and icons exist, with `tests/test_kubernetes.py`. Nothing writes these types yet: the first producer is a collector in another plugin.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-kubernetes-1 | Five Types | Implemented | The five types exist with `tap.computing: runtime`, an icon, and the natural keys above. | `tests/test_kubernetes.py::TestTypes::test_natural_keys`, `::test_dimension_icon_and_declared_key` |
| req-computing-core-kubernetes-2 | A Node's Machine Is A Host | Implemented | The host type `kubernetes-node-uid` is recorded under Host types in use, and a node reaches its host by `BACKED_BY_HOST`; the node carries no operating-system field. | `::TestTypes::test_node_versions_are_null_until_observed`, `::TestEdges::test_the_chain_connects` |
| req-computing-core-kubernetes-3 | Uid Is Identity, Name Is Not | Implemented | A namespace recreated under the same name with a new uid is a second node, found by its own uid; one uid is one node whichever cluster it is drawn under. | `::TestTypes::test_a_recreated_namespace_is_a_second_node`, `::test_one_uid_is_one_node_whichever_cluster_it_is_drawn_under` |
| req-computing-core-kubernetes-4 | The Chain | Implemented | A container reaches its pod, the pod its namespace and its node, the namespace and the node their cluster, the node its host, and the container its image host; an edge wrongly aimed at a namespace, pod, node, container or host is refused. | `::TestEdges::test_the_chain_connects`, `::test_edges_refuse_the_wrong_ends` |
| req-computing-core-kubernetes-5 | Containment Stops Below The Cluster | Implemented | Retiring a cluster with `cascade="contained"` retires nothing beneath it, so a namespace held by two cluster nodes survives one of them retiring; retiring a namespace retires its pods and their containers; retiring a pod retires only its containers; hosts are never retired by any of these. | `::TestEdges::test_retiring_a_cluster_retires_nothing_beneath_it`, `::test_a_namespace_under_two_cluster_nodes_survives_one_retiring`, `::test_retiring_a_namespace_retires_its_pods_and_containers`, `::test_retiring_a_pod_retires_its_containers_only` |
| req-computing-core-kubernetes-6 | Labels Three States | Implemented | `labels` is null when unobserved and `{}` when the object has none; a non-string label value is refused. | `::TestTypes::test_labels_keep_three_states`. `req-grid-node-observation` |
| req-computing-core-kubernetes-7 | Container Keyed By Pod And Name | Implemented | A container is found by `(pod_uid, name)`; a restart that changes `container_id` leaves one node; the same name in two pods is two nodes. | Authorizes the model's `# noqa: DJ001`. `::TestTypes::test_a_restart_changes_the_runtime_id_on_one_container` |
| req-computing-core-kubernetes-8 | Cluster Types Never Merge | Implemented | A cluster written under `kube-system-uid` and one written under another cluster type are two nodes, each found by its own key; nothing merges them. | `::TestTypes::test_a_cluster_under_two_cluster_types_is_two_nodes` |
| req-computing-core-kubernetes-9 | Reported Fields Are Null Until Observed | Implemented | A node's six version fields and a container's `container_id` and `image_reference` are null when no source reported them, never an empty string. | Authorizes the models' `# noqa: DJ001`. `::TestTypes::test_node_versions_are_null_until_observed` |
| req-computing-core-kubernetes-10 | Annotations Three States | Implemented | A namespace, a node and a pod have `annotations`: null when unobserved, `{}` when the object has none, a map of string keys to string values otherwise; a non-string value is refused. A map carrying `kubectl.kubernetes.io/last-applied-configuration`, or any other key on `MANIFEST_ANNOTATION_KEYS`, is refused on create and on update, and the refusal does not repeat the value. | `tests/test_kubernetes.py::TestAnnotations`. |

#### Open Questions

1. Should a running container also have a `host` row of its own (kind `container`), linked from `kubernetes_container`? Nothing needs one yet: the container reaches its image directly, and a container a cloud plugin collects has none.
2. Where does a producer's own "last seen" time for a pod or namespace belong, given the three-level time model is unfinished?
3. When a cluster first written under `assert` is later seen under `kube-system-uid`, what records that the two nodes are one cluster?
4. Can a Kubernetes node be tied to the cloud instance behind it (a cloud provider's instance for a managed-Kubernetes node) from what an inventory reports, and by which field?

#### Prior Art

Read 2026-11-09. Kubernetes identity: kubernetes.io "Object Names and IDs" (uid distinct over a cluster's lifetime), "Pod Lifecycle" and "Nodes"; `kubernetes/api` `core/v1/types.go` at 92de6d8f for the container id format. Cluster identity: OpenTelemetry Kubernetes resource conventions (`k8s.cluster.uid` is the `kube-system` uid), KEP-2149. Graph models compared: Cartography (a018605e: cluster keyed by the `kube-system` uid, namespace and pod by uid, container by pod uid and name), KubeHound (951e69bc), IceKube (811c8b25), kubectl-graph (a05babdf), the Steampipe Kubernetes plugin (71bca5ab). Three or more agree on: pod keyed by uid; container a separate thing under its pod, keyed by pod uid and name; the `kube-system` uid as the cluster's id. They share no edge names, so the edges here follow this plugin's own conventions. Not verified from a primary source: that a restart changes the runtime's container id.

### OS Accounts And Groups
----
RID: `req-computing-core-os-accounts`

Status: `Implemented`

`os_user` and `os_group` are the accounts and groups defined in one host's own account database: a Linux `/etc/passwd` or `/etc/group` entry, or a Windows local SAM account or local group. They follow the pattern every other account type on the grid follows. A person is `identity_core__human`, and each account that person holds points at them with `HELD_BY_HUMAN__identity_core`. That edge's source side is open (wildcard), so an `os_user` can draw it without identity_core naming this plugin and without a new edge.

#### Implementation

**Natural keys.** Both types use `(tap.computing.host, local_id)`. The first is the host-scope dimension, valued by the defining host's own spine key (`machine-id|4c4c…`) and stamped on the envelope; a key may name it because it is `usable_in_keys` (`req-grid-entity-natural-key-28`), and it is fixed once written. `local_id` is the identifier the account database itself uses to tell entries apart and does not re-issue:

- **Windows: the SID.** A rename keeps the SID, so renaming `Administrator`, a common hardening step, leaves one node with a history of names. A builtin group's well-known SID (`S-1-5-32-544`) is the same on every machine, which is one reason the host is part of the key.
- **POSIX: the login name or group name, not the uid or gid.** POSIX lets two names share one id (`root` and `toor`), so keying on the number would merge two accounts. A batch that saw both would also fail as a duplicate. A freed uid is re-issued to the next account created, so a uid key would hand an old account's history and edges to a new one. A rename (`usermod -l`, `groupmod -n`) therefore produces a new node. The old node retires once its host's collector no longer observes it, and its history and edges do not carry over. That matches the account database's own behaviour, where every file naming the old login stops matching.

On POSIX, `local_id` and `name` hold the same string. They are two facts that coincide on that platform: `local_id` is identity and `name` is the reported display name. On Windows they differ.

A directory account or group (Active Directory, LDAP) that a host only resolves is not an `os_user` or `os_group`. The directory defines it, not the host.

**Edges.**

| edge | sentence | kind |
| --- | --- | --- |
| `DEFINES_OS_USER__computing_core` | `<host> DEFINES_OS_USER <os_user>` | containment |
| `DEFINES_OS_GROUP__computing_core` | `<host> DEFINES_OS_GROUP <os_group>` | containment |
| `MEMBER_OF_GROUP__computing_core` | `<os_user> MEMBER_OF_GROUP <os_group>` | reference. Optional property `primary` (bool): `true` when the membership comes from the account's primary-group field (`/etc/passwd`'s gid), `false` when the group's member list names the account |
| `HELD_BY_HUMAN__identity_core` (identity_core's) | `<os_user> HELD_BY_HUMAN <human>` | reference, an assertion. Not owned here |

The containment edges point from host to account because the host's account database is what defines the entry, and because cascade follows outbound edges only. Endpoint rules are declared on the models as well as in the edge files (`OUTBOUND_EDGES` on `host` and `os_user`, `INBOUND_EDGES` on `os_user` and `os_group`). Under the grid's permission union, an undeclared node accepts every edge type, so the edge files alone would not hold.

**`user` is retired, not redefined.** `computing_core__user` described "a human who interacts with computing systems", which is `identity_core__human`, and was keyed on a display name. It was removed in four places:

- the manifest
- the model, its tests and its table: migration `0007_retire_user_rows` deletes every `user` entity, its typed row, each edge incident to one, and each such edge's own spine row; `0008_delete_user` drops the table. Both were deleted by the TAP 0.6.0 migration reset; its `0001_baseline` creates no `user` table
- core's retired-type registry, called from `ready()`, so a seed from an older pin that still carries a `user` node is stripped at the seeding boundary with the reason, instead of failing the boot
- this spec (`req-computing-core-models-5`, Deprecated)

The only consumer was samsite's people seed, which moves to `identity_core__human` in its own change (samsite-tap#33).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-os-accounts-1 | Keyed To The Host | Implemented | `os_user` and `os_group` declare `NATURAL_KEY = (dimension:tap.computing.host, local_id)`. One name on two hosts is two nodes. | `tests/test_host_and_os_accounts.py::TestOsUser::test_same_name_on_two_hosts_is_two_accounts` |
| req-computing-core-os-accounts-2 | SID Survives A Rename | Implemented | A Windows account renamed in place is found again by its SID. | `::TestOsUser::test_windows_account_keeps_its_sid_across_a_rename` |
| req-computing-core-os-accounts-3 | A Shared uid Is Two Accounts | Implemented | Two POSIX names with one uid are two nodes. | `::TestOsUser::test_two_posix_names_sharing_one_uid_are_two_accounts` |
| req-computing-core-os-accounts-4 | Membership Is A Reference | Implemented | `MEMBER_OF_GROUP` connects only `os_user` -> `os_group` and refuses undeclared properties. Retiring a group ends the membership and leaves the account. | `::TestEdges` |
| req-computing-core-os-accounts-5 | User Retired | Implemented | The manifest defines no `computing_core__user`. Core's retired-type registry carries the reason. An older seed's `user` node is stripped rather than failed. A database from before the TAP 0.6.0 migration reset is reloaded, not upgraded, so no stored `user` row survives (the old migration `0007` that deleted them went with the reset). | `tests/test_retired_user.py` |
| req-computing-core-os-accounts-6 | Held By A Human | Implemented | An `os_user` can be the source of `HELD_BY_HUMAN__identity_core` with no change to either plugin's edge set. | Verified on a stack with identity_core installed. Not in this suite, because computing_core does not depend on identity_core. |

### Package Modeling
----
RID: `req-computing-core-package`

Status: `Implemented`

A `package` is one release of something a package manager installs: an apk of a Wolfi image, a deb or rpm, a Python or npm distribution. It is the row an SBOM lists and the unit a vulnerability scanner matches an advisory against (computing-core#33).

#### Implementation

| field | meaning |
| --- | --- |
| `ecosystem` | The package-URL type of the manager: `apk`, `deb`, `rpm`, `pypi`, `npm`, `generic`. Lower-case, an open vocabulary (the purl spec adds types). Identity. |
| `distro` | The distribution that built it: for a distribution package type (`apk`, `alpm`, `deb`, `rpm`), the purl namespace, lower-cased, an os-release `ID` with no release in it (`debian`, `ubuntu`, `rhel`, `amzn`, `alpine`). For every other type, the declared token `none`. Required, never empty. Unbounded text (os-release sets no length). Identity. |
| `distro_release` | The release of that distribution as the writer reports it: the purl `distro=` qualifier (`debian-12`, `amzn-2023`), else whatever the writer's source states. Null when not reported; a writer that knows only the key fields leaves it null. Not identity. |
| `name`, `version` | As the package manager reports them. Identity. For a language ecosystem whose purl has a namespace, `name` carries it as the purl spells it, decoded: `org.example/foo` (Maven group and artifact), `@scope/foo` (npm), `github.com/acme/tool` (Go module path). |
| `architecture` | `x86_64`, `aarch64`, `noarch`; empty where the ecosystem has none. The value of the observation that last wrote it. Not identity. |
| `purl`, `cpe`, `license` | CycloneDX component fields of the same names. `license` holds an SPDX expression. `purl` is kept whole, qualifiers included (`arch`, `distro`, `upstream`); nothing trims or rebuilds it. |
| `cpe_candidates` | The other CPE 2.3 names a document lists for the same component (Syft writes them as repeated `syft:cpe23` properties: `libssl3` carries three beside its `cpe`). A list of strings, each starting `cpe:2.3:`, never repeating `cpe`; empty where the document lists none. Not identity. |
| `source_document` | Which document the most recent observation came from: `sbom`, `uv.lock`, `supplemental`. Not identity. |

The names follow CycloneDX components so an SBOM row maps in without translation. CycloneDX `bom-ref` is not stored: it is a document-local handle, not identity. File hashes are not stored: no inventory column needs them, and the SBOM remains the place that carries them.

**Why `(ecosystem, distro, name, version)` and not the purl.** A purl for an apk carries `arch` and `distro` qualifiers that differ between two scans of the same package. Identity is the facts every writer can state; the qualifiers that matter are columns.

**Why `distro` is identity (George, Q95, 2026-12-13).** One name at one version is a different build on each distribution that ships it: Debian's `openssl 3.0.11-1` and Ubuntu's are different bytes, and a distribution's advisory speaks for its own build only. Before this, both were one node, so a finding or an advisory for one was joined to hosts running the other. A writer that cannot name the distribution of a distribution package does not write the package: an empty or guessed `distro` would put it back on that shared node.

**The release is not identity.** `bookworm` and `trixie` builds of one Debian package carry different versions, so the version already tells them apart; where two releases ship the very same version string, it is the same source build. Keying on the release would also split what writers can agree on: an SBOM names the release, and a scanner that reports only an OS family does not.

**Language ecosystems carry `none`, never an empty string (Q95; explicit over silent, Q85c).** A PyPI wheel or an npm tarball is the same artifact on every distribution, so it has no distribution, and the key says so in a word a reader can see. Validation refuses `none` on a distribution package type and anything but `none` on every other type, so the two cannot be mixed up. Adding a distribution package type (one whose purl namespace is the distribution) is one entry in `package_identity.DISTRO_PURL_TYPES`.

**A language package's name carries its namespace (George, Q96, 2026-12-13).** Two Maven artifacts named `core` at `1.0` under `org.a` and `org.b` are two packages; before this they were one node, because the namespace was dropped. The purl's own spelling is used (decoded), because the purl is what every writer has in common.

**`distro` spellings: an open vocabulary with named conventions.** computing_core refuses no distribution it has not heard of. Writers use the os-release `ID` of the distribution, because it is what Syft (and so Anchore) writes as the purl namespace, and it is easy to derive from an OS string. The conventions, so that writers land on one node:

| Distribution | `distro` | Not |
| --- | --- | --- |
| Amazon Linux (all releases) | `amzn` | `amazon`, `amazonlinux`, `al2023` |
| Red Hat Enterprise Linux | `rhel` | `redhat` (the purl specification's examples use it; Syft does not) |
| Oracle Linux | `ol` | `oracle`, `oraclelinux` |
| SUSE Linux Enterprise Server | `sles` | `suse` |
| openSUSE Leap | `opensuse-leap` | `opensuse` |
| AlmaLinux, Rocky Linux | `almalinux`, `rocky` | |
| CentOS, Fedora | `centos`, `fedora` | |
| Debian, Ubuntu | `debian`, `ubuntu` | |
| Alpine, Wolfi, Chainguard | `alpine`, `wolfi`, `chainguard` | |
| Azure Linux / CBL-Mariner | `azurelinux`, `mariner` (as the system's own os-release states) | |
| Arch Linux (`alpm`) | `arch` | `archlinux` |

A writer whose source names a distribution another way maps it to this column and says so in its own spec. A spelling not listed is accepted as written and should be added here.

**`distro` here is not `package_stream.distro`.** A stream's `distro` is the distribution *release* in the source's own spelling (req-computing-core-package-stream), because a vendor's per-stream statement is about one release. A package's `distro` is the distribution alone, and its release is `distro_release`. The two are different facts under one word; the stream's is left as it is for now.

**Rows written before the field.** Migration `0007_package_distro` adds `distro` with an empty value on existing rows and does not guess one; validation refuses the empty value on the row's next write. The grid is reloaded rather than migrated (pre-users, 2026-11-13), so a reload replaces them.

**The parser (req-computing-core-sbom-parse).** For a component of a distribution package type, `distro` is its purl namespace; where the purl has none, it is the one distribution the document states for the system it describes (its `operating-system` component's `syft:distro:id`, else its name), and where the document states none or two, the component becomes no package (`skipped_components` names why). `distro_release` is the purl's `distro=` qualifier. The vulnerability reader applies the same rule (req-computing-core-sbom-vulns-4). Two architectures of one release are one node, because a vulnerability attaches to the release and the inventory counts it once. The cost is that `architecture` and `source_document` hold the last observation's value when two documents disagree.

**A package is not a library.** A package may bundle many things; a `library` is code built or vendored outside a package manager. A package that ships a library draws `SHIPS_LIBRARY`. A scanner finding attaches to a package through the existing `CARRIES_COMPLIANCE_FINDING` edge, whose source side is open.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-package-1 | Keyed By Ecosystem, Name And Version | Implemented | `computing_core__package` declares `NATURAL_KEY = (ecosystem, distro, name, version)` (`distro` since -9) and all are required. The same name in another ecosystem, or another version, is another node. | `tests/test_software_inventory.py::TestPackage::test_found_again_by_ecosystem_name_and_version` |
| req-computing-core-package-2 | Architecture And Source Are Not Identity | Implemented | Changing `architecture` or `source_document` leaves the row findable by its key. | `::TestPackage::test_architecture_and_source_document_are_not_identity` |
| req-computing-core-package-3 | Ecosystem Is A Purl Type | Implemented | `ecosystem` is a lower-case purl type; an upper-case or empty value is refused. | `::TestPackage::test_ecosystem_is_a_purl_type` |
| req-computing-core-package-4 | Runtime Dimension | Implemented | A package carries `tap.computing: runtime`. | `::TestPackage::test_create_and_display` |
| req-computing-core-package-5 | Findings Attach Without A New Edge | Implemented | A `compliance_core` finding attaches to a package or a library with `CARRIES_COMPLIANCE_FINDING`; this plugin adds no finding edge. | `::TestEdges::test_a_scanner_finding_attaches_to_a_package_or_a_library` runs only on a grid with compliance_core installed. |

#### Why the purl, CPE and candidates are stored whole (2026-10-15)

A scanner matches on exactly what a document carries, so a thinner row finds less. Measured 2026-10-15 with Grype v0.120.1 on the tap-web SBOM of image `sha256:a9149a88…` (192 components; the full document gives 91 matches over 27 vulnerability ids), rebuilding the document from only the fields named:

| fields given to the scanner | matches | lost |
| --- | --- | --- |
| name, version, purl with `upstream=`, `cpe`, `syft:cpe23` candidates, distro | 91 | none |
| the same without the candidates | 89 | 2 (`python-3.14`) |
| the same without `cpe` | 50 | 41 (the self-built `openssl-fips-provider` matches by CPE alone) |
| purl with the `upstream=` qualifier removed, no `cpe` | 12 | 79 (`libssl3`, `libcrypto3`, glibc and python drop out, because Wolfi advisories are filed against the origin package) |

The distro resolved from the purl `distro=` qualifier even with no operating-system component, so the operating system is stored for the graph, not for the scan.

#### Acceptance Criteria (package, continued)

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-package-6 | Whole Purl Kept | Implemented | The `purl` column holds the purl exactly as the document gave it, `arch`, `distro` and `upstream` qualifiers included. The parser does not trim, normalise or rebuild it. | `tests/test_sbom_parse.py::TestMatchingFieldsSurvive::test_purl_qualifiers_survive`, `tests/test_software_inventory.py::TestPackage::test_whole_purl_is_stored_as_given`. The 1024-character column already holds them; the gap found 2026-10-15 was a bundle that wrote bare purls (177 of 178 rows). |
| req-computing-core-package-7 | CPE Candidates Are A Schema'd List | Implemented | `cpe_candidates` accepts a list of unique strings each beginning `cpe:2.3:` and refuses anything else; it defaults to the empty list and never repeats `cpe`. Declared in both `FIELD_CRUD_SCHEMA` and `FIELD_VALIDATION_SCHEMA` (a JSON column with no schema is `{type: object}` and blocks strict validation). | `tests/test_software_inventory.py::TestPackage::test_cpe_candidates_default_to_the_empty_list`, `::test_cpe_candidates_hold_a_list_of_cpe23_names`, `::test_cpe_candidates_refuse_anything_else`, `::test_cpe_candidates_never_repeat_cpe`, `::test_cpe_candidates_are_declared_in_both_schemas`. Additive migration `0011`. |
| req-computing-core-package-9 | Keyed By Ecosystem, Distro, Name And Version | Implemented | `computing_core__package` declares `NATURAL_KEY = (ecosystem, distro, name, version)` and all four are required. One name and version under two distributions is two nodes. `distro` is refused when empty, when `none` on a distribution package type (`apk`, `alpm`, `deb`, `rpm`), when anything but `none` on any other type, and when a distribution package's value is not an os-release ID. | `tests/test_package_distro.py::TestKey`. |
| req-computing-core-package-10 | The Parser States The Distribution And The Namespace | Implemented | The SBOM parser writes a distribution package's `distro` from its purl namespace, lower-cased, else from the document's one operating system, else skips the component naming why (a distribution purl whose namespace has more than one segment is skipped too, never collapsed onto its first); `distro_release` from the `distro=` qualifier; a language package's `distro` as `none` and its `name` with its purl namespace (`org.example/foo`, `@scope/foo`, a Go module path). The vulnerability reader keys a package the same way. | `tests/test_package_distro.py::TestParser`. |
| req-computing-core-package-11 | Release Is Not Identity | Implemented | Changing `distro_release` leaves the row findable by its key; a writer may leave it null. | `tests/test_package_distro.py::TestKey`. |
| req-computing-core-package-8 | One Observation, Never A Join | Implemented | `architecture` holds the one value the document gave for this component (the `arch=` qualifier). No writer concatenates two architectures into one string. | `tests/test_sbom_parse.py::TestOneArchitectureNeverAJoin`, `tests/test_software_inventory.py::TestPackage::test_architecture_is_one_value_never_a_join`. Found 2026-10-15: the inventory bundle held `aarch64, x86_64` in one column. The release is one node across architectures (above), so the column is the last observation, not a set. |

### Source Package Modeling
----
RID: `req-computing-core-source-package`

Status: `Implemented`

A `source_package` is the upstream source a package manager builds one or more binary packages from: an apk origin such as `glibc-2.44` or `python-3.14`, a deb `Source:`, an rpm source RPM. A vulnerability scanner reports against the binary `package`, but the thing to fix is the source: Trivy reports the same glibc CVEs against five installed apks and the same Python CVE against four, which a per-component count reads as five or four components (computing-core#38). George chose a node and an edge over a field on `package`, so counts and joins stay in Gryphon, whose aggregate needs an edge in the `MATCH`.

#### Implementation

| field | meaning |
| --- | --- |
| `ecosystem` | The package-URL type of the manager that builds it: `apk`, `deb`, `rpm`. Lower-case, an open vocabulary, as for `package`. Identity. |
| `distro` | The distribution that built it, by `package`'s rule (`package_identity`): an os-release ID for a distribution package type, `none` for a language ecosystem; required, never empty, unbounded text. The parser takes it from the binary package that draws the edge: a source is built by the same distribution as its binaries. Identity (req-computing-core-source-package-5). |
| `name`, `version` | As the package manager reports them: the apk `o:` origin name, and the version of the binary package that names it; for rpm, the name and the version-release of the source RPM's file name (`openssh-9.9p1-17.el9.src.rpm` is `openssh`, `9.9p1-17.el9`), which carries no epoch. Members of one origin do not always share a version (see Observed), so one origin name can be more than one node. Identity. |

**Why the distribution is identity (George, Q99, 2026-12-13).** Debian's and Ubuntu's `openssl` source at one version are different sources: each distribution patches and builds its own. Once `package` was keyed by distribution (req-computing-core-package-9), a source keyed without it was the one place two distributions' binaries still met on one node through `DERIVES_FROM_SOURCE_PACKAGE`, so a count or fix by source would mix them (computing-core-tap#143). Migration `0009_source_package_distro` adds `distro` with an empty value on existing rows, refused on their next write; the grid is reloaded, not migrated. The natural-key btree becomes a hash index on `name` under core's own index name, as for `package`.

The node holds the key and nothing else. `purl`, `cpe`, `license` and `architecture` are facts about an installed binary and stay on the `package`; a source supplies a field of its own only when a source of data does, and none does yet.

**Observed (read 2026-10-15 from the apk database of the tap-web image).** All 101 records carry an `o:` line; they come from 69 source packages, 11 of which build more than one binary package. 47 of the 101 packages are their own origin. That older image's members of an origin shared one version; the SBOM of a later tap-web image does not hold to it (read 2026-10-15): of its 70 origin names, `openssl` is 3.6.4-r8 for `libssl3` and `libcrypto3` and 3.6.5-r2 for `openssl` and `openssl-dev`, and `postgresql-18` is 18.6-r5 for five members and 18.6-r4 for four, so the 70 names are 72 `(ecosystem, name, version)` source packages. Anything that joins a scanner finding to a source package must therefore go by the origin NAME, which is what Grype files `libssl3` findings against, and not by the one node a package happens to point at. The 14 package names in the Trivy alerts collapse to 6 sources (`glibc-2.44`, `python-3.14`, `openssl`, `busybox`, `py3-pip`, `zlib`).

**Every package draws the edge, including one that is its own source.** `DERIVES_FROM_SOURCE_PACKAGE` runs `package` to `source_package` even where the origin is the package itself, so a join by source never needs a fallback branch. The one exception is an rpm whose document states no source RPM (`gpg-pubkey`, a key imported into the rpm database, names none): it draws no edge, because a source package's version cannot be guessed, and a reader joining by source falls back to the binary's own name (atc2's Q39 recommendation c, which George approved on 2026-12-11; computing-core-tap#139). Ecosystems with no binary/source split (pypi, npm) have no such edge. Nothing in this plugin emits these types yet; a collector or bundle does.

**A source package is not a package.** The two are different nodes of different types even when name and version coincide, because one is what is built and the other is what is installed; a finding attaches to the package (`CARRIES_COMPLIANCE_FINDING`) and is counted by following the edge to the source.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-source-package-1 | Keyed By Ecosystem, Name And Version | Implemented | `computing_core__source_package` declares `NATURAL_KEY = (ecosystem, distro, name, version)` (`distro` since -5) and all are required. The same name in another ecosystem, or another version, is another node. | `tests/test_software_inventory.py::TestSourcePackage::test_found_again_by_ecosystem_name_and_version`, `::test_key_fields_required` |
| req-computing-core-source-package-2 | Ecosystem Is A Purl Type | Implemented | `ecosystem` is a lower-case purl type; an upper-case or empty value is refused. | `::TestSourcePackage::test_ecosystem_is_a_purl_type` |
| req-computing-core-source-package-3 | Key Only, Runtime Dimension | Implemented | The node has no `purl`, `cpe`, `license`, `architecture` or `source_document` column, and carries `tap.computing: runtime`. | `::TestSourcePackage::test_it_holds_the_key_and_nothing_else`, `::test_create_and_display` |
| req-computing-core-source-package-4 | Many Packages, One Source; Self-Origin Still Drawn | Implemented | Several packages draw the edge to one source package, a package that is its own origin is still two nodes joined by the edge. | `::TestSourcePackage::test_a_package_and_its_source_package_are_two_nodes`, `::TestEdges::test_one_source_package_has_many_packages_and_a_self_origin_still_gets_the_edge` |
| req-computing-core-source-package-5 | Keyed By The Distribution That Built It | Implemented | `distro` is part of the key and follows `package`'s rule: a distribution package type (`apk`, `alpm`, `deb`, `rpm`) requires an os-release ID, every other type requires `none`, and an empty value, `none` on a distribution type, or anything but `none` on another type is refused. The parser gives a source package the distribution of the binary that draws the edge to it, so one source name and version built by two distributions is two nodes. | `tests/test_package_distro.py::TestSourcePackageDistro`, `tests/test_software_inventory.py::TestSourcePackage`. George, Q99, 2026-12-13. |

### Package Stream Modeling
----
RID: `req-computing-core-package-stream`

Status: `Implemented`

A `package_stream` is one binary or source package name as one distribution release ships it from one repository, across every version it has shipped or will ship. Which of the two a stream names is the writer's, stated in its own spec: a vendor that states its verdict per source package (Amazon Linux's CSAF VEX feed, the Ubuntu and Debian security trackers) is written as a stream of the source package's name, and one that states it per binary package as a stream of the binary's (vuln-mosaic-tap#111). A source-named stream and a binary-named stream that share a name on the same release and repository (a binary named like its source, such as `openssl`) are one node, and that is intended: they are the same shipped stream, and each writer's statements about it stay separate nodes keyed by their own producer, so no writer's verdict replaces another's. Distribution vendors publish their verdict on a vulnerability per stream, not per release: "fixed in this package on this release", "this package on that release is not affected", "no fix planned". Such a statement has no version, because it covers the whole stream, so a `package` (one release, keyed with its version) cannot be its subject, and a statement that says "not affected" may concern a stream no host has installed. The first writer is vuln_mosaic's distribution-advisory source, whose VEX statements point at a stream through `SCOPED_TO_COMPLIANCE_VEX_PRODUCT` (George via atc2, Q23a, 2026-12-10).

**The join is the reader's.** Nothing here links a host's installed `package` to its stream. A VDR plugin makes that join from the package's name and the host's distribution release, because deciding which stream a host is on is a judgement about the host, not a fact the stream's writer observed. A stream named after a source package is joined through the package's source package (`DERIVES_FROM_SOURCE_PACKAGE`), and otherwise by the package's own name.

**It is not a source package.** A `source_package` is what is built, at one version; a stream is what is shipped under one name, at every version, even when that name is a source package's. A distribution can ship two streams of the same software from different repositories (an alternative kernel line in an optional repository beside the main one), which is why the repository is part of the key.

#### Implementation

| field | meaning |
| --- | --- |
| `ecosystem` | The package-URL type of the manager that ships it: `apk`, `deb`, `rpm`. Lower-case, open, as for `package`. Identity. |
| `distro` | The distribution release, in the source's own spelling. Open: computing_core names no distributions and holds no conventions for one; the writer's spec says how its source spells them. Identity. |
| `repository` | The repository the stream ships from, by the name the source gives, the distribution's main repository included. Required and never empty: a source that does not name the main repository has it named by the writer, as a stated convention in the writer's spec, so an empty value never stands for "the usual one". Identity. |
| `name` | The binary package name, as `package.name` holds it, or the source package name, as `source_package.name` holds it, whichever the writer's source states its verdict on. Identity. |

The node holds the key and nothing else: no version, no `purl`, `cpe` or `architecture`, which are facts about one installed release. `distro` and `repository` are unbounded text (no vendor length is assumed), so no btree index holds them: a btree entry is capped near 2.7 KB and a long value would fail in the database instead of storing. The natural-key search index is a hash index on `name` (bounded at 255, as `package.name` is), declared under core's own index name so core does not generate its composite btree, the same way `host_group` does. It carries `tap.computing: runtime`, as `package` and `source_package` do. Migration `0006_package_stream`, depending on `tap_grid 0001_baseline`.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-package-stream-1 | Keyed By Ecosystem, Distro, Repository And Name | Implemented | `computing_core__package_stream` declares `NATURAL_KEY = (ecosystem, distro, repository, name)`. The same name in another repository, distro or ecosystem is another node. | `tests/test_package_stream.py::TestPackageStream::test_found_again_by_its_four_key_fields`, `::test_another_repository_is_another_stream` |
| req-computing-core-package-stream-2 | Every Key Field Declared, None Empty | Implemented | Each of the four is required on create, and an empty `distro`, `repository` or `name` is refused, so the main repository is never an empty string. | `::TestPackageStream::test_key_fields_required`, `::test_an_empty_key_field_is_refused` |
| req-computing-core-package-stream-3 | Ecosystem Is A Purl Type | Implemented | `ecosystem` is a lower-case purl type; an upper-case or empty value is refused. | `::TestPackageStream::test_ecosystem_is_a_purl_type` |
| req-computing-core-package-stream-4 | Key Only, No Version, Runtime Dimension | Implemented | The node has no `version`, `purl`, `cpe` or `architecture` column, carries `tap.computing: runtime`, and displays as `name (distro, repository)`. | `::TestPackageStream::test_it_holds_the_key_and_nothing_else`, `::test_create_and_display` |
| req-computing-core-package-stream-5 | No Join Written Here | Implemented | computing_core declares no edge to or from `package_stream`; a statement's product edge reaches it through its own wildcard, and the package-to-stream join is the reader's. | `::TestPackageStream::test_declares_no_edges` |
| req-computing-core-package-stream-6 | A Long Distro Or Repository Stores | Implemented | A `distro` or `repository` of several kilobytes of incompressible text is stored and found again by its key, because no btree index holds either column; the display name composed from them is clamped to the spine's 255-character name column, since it is a label and never identity. | `::TestPackageStream::test_a_long_distro_or_repository_is_stored_and_found_again`. Review round 1 on PR# 137 - computing-core-tap (Codex). |

### Library Modeling
----
RID: `req-computing-core-library`

Status: `Implemented`

A `library` is a programmatic library an application imports or links that was built or vendored outside a package manager: the OpenSSL FIPS provider compiled from a pinned tarball, the `cryptography` distribution compiled from its sdist (computing-core#33). These are the components an SBOM knows only because someone declared them (tap `req-cicd-sbom-3`), and the ones a vulnerability has to be attributed to by hand.

#### Implementation

| field | meaning |
| --- | --- |
| `ecosystem`, `name`, `version` | As for `package`. `generic` for a tarball with no registry. Identity. |
| `language` | Implementation language: `c`, `python`, `rust`, `go`. |
| `purl`, `cpe`, `license` | As for `package`. For a `pkg:generic` library the CPE is what lets an advisory feed match at all (tap `docker/sbom-supplemental.json`). |
| `source_kind` | `self-built`, `source-built` or `copied-image`: how it entered the artifact without a package manager installing it. The first and last are the supplemental manifest's `source_kind`; `source-built` is a registry package compiled from its sdist (tap `req-cicd-sbom-12-6`). `null` means not observed. |
| `source_url` | Where the source it was built from was fetched. |
| `path` | Where it sits in the artifact. |

**Cryptography is an edge.** Whether a library carries cryptography is the presence of `CARRIES_CRYPTO_PROVIDER` to a `crypto_provider`, which also says which provider and its disposition. There is no `carries_cryptography` column: it would be a second writable copy of that edge. A library that carries cryptography nobody has classified yet has an edge to a `crypto_provider` whose `boundary` is `null`.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-library-1 | Keyed By Ecosystem, Name And Version | Implemented | `computing_core__library` declares `NATURAL_KEY = (ecosystem, name, version)`; all three are required. | `tests/test_software_inventory.py::TestLibrary::test_key_fields_required` |
| req-computing-core-library-2 | Distinct From Package | Implemented | A package and a library of one name and version are two nodes of two types; neither is a subtype of the other. | `::TestLibrary::test_a_package_and_a_library_of_one_name_are_two_nodes` |
| req-computing-core-library-3 | Source Kind Is Closed, Null Is Unobserved | Implemented | `source_kind` accepts only the three values or `null`. | Authorizes the model's `# noqa: DJ001  (req-computing-core-library-3)`. `::TestLibrary::test_source_kind_is_a_closed_vocabulary_and_null_is_unobserved` |
| req-computing-core-library-4 | Cryptography Is Not A Column | Implemented | The model has no field recording that it carries cryptography; the `CARRIES_CRYPTO_PROVIDER` edge is that fact. | `::TestLibrary::test_cryptography_is_an_edge_not_a_column` |

### Operating System Modeling
----
RID: `req-computing-core-operating-system`

Status: `Implemented`

An `operating_system` is an OS as a distro publishes it: Wolfi, Ubuntu 24.04, Windows Server 2022. It is the `operating_system` row of the model catalog (`req-computing-core-models`), built. A `host` runs one with `RUNS_OPERATING_SYSTEM`.

#### Implementation

| field | meaning |
| --- | --- |
| `os_id` | `/etc/os-release` `ID`: `wolfi`, `ubuntu`, `debian`. Identity; must not be empty. |
| `version_id` | `VERSION_ID` exactly as reported, even when it is a placeholder (Wolfi reports `20230201` on every build). Empty when the OS reports none. `(unknown)` when the writer knows the distribution and was not told its version. Identity. |
| `build_id` | `BUILD_ID` where the distro sets one; for a rolling distro, what pins the build (for a container, the digest of the pinned base image). Empty means none and not rolling. Identity. |
| `name` | Display name (`NAME`). |
| `vendor` | Who publishes it. |
| `rolling` | `true` for a rolling-release distro, whose `version_id` does not identify a build. `null` means not observed. |
| `base_image` | The image reference, with digest, this OS came from, when it came from one. |
| `end_of_life` | An ISO date. `null` means none published or not observed. |

**Why three parts.** Wolfi is a rolling distribution: `ID=wolfi` and a fixed placeholder `VERSION_ID` on every build. Keyed on those two alone, every Wolfi image ever built would be one node, and a vulnerability fixed in the 2026-10 base would read as present in the 2026-05 one. The real identity is the pinned base-image digest together with the installed package set; the digest goes in `build_id`, and the package set is the `package` nodes the hosts running that image install. All three key parts must be present in a write: a collector that forgot `build_id` would otherwise mint a node indistinguishable from an OS that reports none.

**A version unknown is its own value.** A writer that knows the distribution and was not told its version (a scanner's OS string naming `Red Hat Enterprise Linux 9` and no minor) writes `version_id` `(unknown)`, exported as `OPERATING_SYSTEM_VERSION_UNKNOWN` from the pure module `tap_plugin.computing_core.operating_system_identity`. It is not `""`, which says the OS reports none, and not `null`, which a natural key cannot hold (a null key part is never found again, so every write would mint another node). os-release allows only lower-case letters, digits, `.`, `_`, `-` and `~` in `VERSION_ID`, so the parenthesised value is never a real release. One node per distribution carries it, shared by every host in that state; a consumer compares against the constant and can tell "release unknown" from "reports none" and from a real release. An SBOM reports what the image holds, never a writer's "not told", so the SBOM parser skips a component that carries the value and counts it (George, Q245 a, 2026-12-18; QLY-12, qualys-tap#176).

**`host.os` is not migrated.** `host.os` remains the free-text report of the same fact (`req-computing-core-host` says it "can become its own `operating_system` node later without migrating this field"). Nothing derives one from the other.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-operating-system-1 | Keyed By Id, Version And Build | Implemented | `computing_core__operating_system` declares `NATURAL_KEY = (os_id, version_id, build_id)`. A rename of `name` leaves the row findable. | `tests/test_software_inventory.py::TestOperatingSystem::test_found_again_across_a_rename_of_the_display_name` |
| req-computing-core-operating-system-2 | A Placeholder Version Does Not Merge Builds | Implemented | Two operating systems with one `os_id` and `version_id` and different `build_id` are two nodes. | `::TestOperatingSystem::test_a_placeholder_version_id_does_not_merge_two_builds` |
| req-computing-core-operating-system-3 | Every Key Part Is Present | Implemented | A write missing `os_id`, `version_id` or `build_id` is refused; `version_id` and `build_id` may be empty strings, `os_id` may not. | `::TestOperatingSystem::test_every_key_part_must_be_present`, `::test_os_id_must_not_be_empty_but_the_others_may_be` |
| req-computing-core-operating-system-4 | Null Is Unobserved | Implemented | `rolling` and `end_of_life` default to `null`; `end_of_life` accepts only an ISO date. | `::TestOperatingSystem::test_rolling_and_end_of_life_default_to_unobserved`, `::test_end_of_life_is_an_iso_date` |
| req-computing-core-operating-system-5 | Host OS Stays Free Text | Implemented | `host.os` is unchanged and still accepts a free-text report. | `::TestOperatingSystem::test_host_os_stays_the_free_text_report` |
| req-computing-core-operating-system-6 | A Version Unknown Is Its Own Value | Implemented | `OPERATING_SYSTEM_VERSION_UNKNOWN` is `(unknown)`, outside os-release's `VERSION_ID` characters; an operating system written with it is one node, found again by it, apart from the same distribution with `version_id` `""`. | `::TestOperatingSystem::test_an_unknown_version_is_its_own_node_found_again`. George, Q245 a. |
| req-computing-core-operating-system-7 | No SBOM Carries It | Implemented | A CycloneDX operating-system component whose version (or `syft:distro:versionID`) is the reserved value is skipped and counted, never written. | `test_sbom_parse.py::test_a_document_naming_the_reserved_unknown_version_is_skipped_and_counted` |

### Crypto Provider Modeling
----
RID: `req-computing-core-crypto-provider`

Status: `Implemented`

A `crypto_provider` is a cryptographic implementation found in an artifact, and what was decided about it. It is the finding tap's crypto-BOM gate produces (`req-fips-crypto-bom`) put on the grid: the OpenSSL FIPS provider, a Go binary's `crypto/tls`, a Rust crate's `aws-lc-rs`, a `libsodium` wheel. FIPS is not "everything uses OpenSSL"; it is that every provider that can execute is the validated module, an equivalent, proven unreached, or named out of boundary. This node is where that disposition is readable without running the scanner.

#### Implementation

| field | meaning |
| --- | --- |
| `scope` | What was scanned: the image or environment the finding is from (`tap-web`), or a plugin slug. Identity. |
| `artifact` | Where it was found: an absolute path (`/usr/lib/ossl-modules/fips.so`), or `dist:<name>` for an installed distribution. Identity. |
| `provider` | The implementation, by the registry's name: `openssl-system`, `openssl-fips-provider`, `go-crypto`, `rust-aws-lc-rs`, `libsodium`. Identity. |
| `provider_kind` | `fips-module` (the validated module itself), `system-openssl` (routes through it), `embedded-openssl`, `non-openssl`. Required. |
| `boundary` | The disposition, spelled as tap's `Boundary`: `validated`, `fips-mode-unvalidated-build`, `out-of-boundary`, `unreached`, `must-fix`. `null` means detected and not dispositioned, which the gate fails closed on. |
| `rationale` | Why that boundary: the registry's reviewed sentence. |
| `fips_validation` | The validation status of the module as shipped, as a sentence. |

**Presence, never material.** The node records that an implementation is present and what was decided. It has no field that could hold key material, a fingerprint or file contents, and a test fails if one is added. The CycloneDX CBOM `cryptographic-asset` models algorithms, protocols, certificates and key material and has no implementation-level disposition, so none of its fields are borrowed.

**`validated` is not a claim made here.** A provider whose `boundary` is `fips-mode-unvalidated-build` runs in FIPS mode but is not CMVP-validated as shipped; the distinct value exists so presence cannot be read as a certificate. This plugin stores the disposition a collector reports and verifies nothing.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-crypto-provider-1 | Keyed By Scope, Artifact And Provider | Implemented | `computing_core__crypto_provider` declares `NATURAL_KEY = (scope, artifact, provider)`; a change of `boundary` leaves the row findable, and the same finding in another scope is another node. | `tests/test_software_inventory.py::TestCryptoProvider::test_found_again_by_scope_artifact_and_provider` |
| req-computing-core-crypto-provider-2 | Boundary Vocabulary Matches The Registry | Implemented | `boundary` accepts exactly the five values of tap's `Boundary`, and nothing else. | `::TestCryptoProvider::test_every_registry_boundary_is_accepted`, `::test_boundary_is_closed_and_null_is_unclassified` |
| req-computing-core-crypto-provider-3 | Null Is Unclassified | Implemented | A provider written without `boundary` is stored with `null`, not refused and not defaulted to a safe-looking value. | Authorizes the model's `# noqa: DJ001  (req-computing-core-crypto-provider-3)`. `::TestCryptoProvider::test_boundary_is_closed_and_null_is_unclassified` |
| req-computing-core-crypto-provider-4 | Kind Is Required And Closed | Implemented | `provider_kind` is required and accepts only the four values. | `::TestCryptoProvider::test_required_fields`, `::test_provider_kind_is_closed` |
| req-computing-core-crypto-provider-5 | No Field Can Hold Key Material | Implemented | The model has no column named for a key, fingerprint, secret, content or hash. | `::TestCryptoProvider::test_it_has_no_field_that_could_hold_key_material` |

### Software Inventory Edges
----
RID: `req-computing-core-inventory-edges`

Status: `Implemented`

Six edges connect the inventory types to `host`, `program` and each other. Each is a reference, not containment: a package, library, operating system or provider outlives and is shared by the things pointing at it, so none is in any model's `CONTAINMENT_EDGES`, and retiring a host leaves them. None carries properties; each declares the plain identity (`discriminators: []`). All carry `tap.computing: runtime`.

#### Implementation

| edge | sentence | justification |
| --- | --- | --- |
| `INSTALLS_PACKAGE__computing_core` | `<host> INSTALLS_PACKAGE <package>` | the packages table of an image or host |
| `DERIVES_FROM_SOURCE_PACKAGE__computing_core` | `<package> DERIVES_FROM_SOURCE_PACKAGE <source_package>` | the source a binary package is built from (computing-core#38): the apk `o:` origin, a deb `Source:`, an rpm source RPM. Drawn for every package, including one that is its own source. `DERIVES_FROM` alone would end in a preposition (`req-tap-plugin-edge-naming`), so the object noun is part of the slug |
| `SHIPS_LIBRARY__computing_core` | `<package> SHIPS_LIBRARY <library>` | a library a package bundles (computing-core#33); a library built outside a package manager has none |
| `LOADS_LIBRARY__computing_core` | `<program> LOADS_LIBRARY <library>` | which software runs a library. `LINKS_LIBRARY` (the issue's proposal) is not true of a Python import, and the question is the same |
| `RUNS_OPERATING_SYSTEM__computing_core` | `<host> RUNS_OPERATING_SYSTEM <operating_system>` | the operating-systems table. `RUNS_ON` would end in a preposition (`req-tap-plugin-edge-naming`) |
| `CARRIES_CRYPTO_PROVIDER__computing_core` | `<library \| package \| program> CARRIES_CRYPTO_PROVIDER <crypto_provider>` | the crypto-providers table's "carried by" column. One relationship, three kinds of code: the library is the provider, or embeds it, or routes its cryptography through it |

There is no operating-system-to-package edge: which packages an OS comprises is the packages its hosts install, and a second statement of that would be two copies. There is no container-image type here; a container is a `host` with `kind: container`.

### Runtime Edges
----
RID: `req-computing-core-runtime-edges`

Status: `Implemented`

Two edges say what a node runs. Both are references, not containment (no model lists either in `CONTAINMENT_EDGES`, no cascade follows them), declare the plain identity and no properties, and carry `tap.computing: runtime`. Both have an open source, because what runs a program or an image is not enumerable and the first source of `RUNS_IMAGE` is a container a cloud plugin collects, which this plugin must not name.

#### Implementation

| edge | sentence | justification |
| --- | --- | --- |
| `RUNS_PROGRAM__computing_core` | `<any node> RUNS_PROGRAM <program>` | one verb for both uses: a container runs gunicorn, and gunicorn runs tap-web. Target `computing_core__program` |
| `RUNS_IMAGE__computing_core` | `<any node> RUNS_IMAGE <host>` | a container runs the image it was started from. The target is a `computing_core__host` of kind container, the image host (see above: there is no image type). Target `computing_core__host` |

The verb is `RUNS_*`, as in `RUNS_OPERATING_SYSTEM` here and the `RUNS_*` edges cloud plugins declare for their own services, tasks and containers, so a path from a service down to a program reads in one verb. It stands in for the candidate `EXECUTES` in the table under [Edge Types](#edge-types).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-runtime-edges-1 | Program And Image Sentences Connect | Implemented | `RUNS_PROGRAM` connects any node to a `program` and `RUNS_IMAGE` any node to a `host`, each carrying `tap.computing: runtime`; a program may run a program, so a container-to-gunicorn and a gunicorn-to-tap-web edge are the same type. | `tests/test_application_flow.py::TestEdges::test_runs_program_and_runs_image_connect` |
| req-computing-core-runtime-edges-2 | Target Type Is Enforced Where Declared | Implemented | `RUNS_PROGRAM` to a `host` is refused. The edge definition's `targets` is a grant, not a restriction, so a target type that declares no edges (`program`, `tcp_connection`) stays open at its end, exactly as in `req-computing-core-inventory-edges-2`. | `::TestEdges::test_runs_program_to_a_host_is_refused` |
| req-computing-core-runtime-edges-3 | References, Open Source, Plain Identity | Implemented | Both edges omit `sources`, declare the plain identity and no properties, carry `tap.computing: runtime`, and retiring the source with `cascade="contained"` leaves the target. | `::TestEdges::test_runs_edges_are_open_at_the_source_plain_and_not_containment` |
| req-computing-core-runtime-edges-4 | An Operating System Holds Its Programs | Implemented | `RUNS_PROGRAM` from an `operating_system` to a `program` connects: the operating system holds the programs that are part of it (an init system, an SSH daemon, a shell) and every host running that operating system inherits them. No new edge is drawn for this; the semantics are recorded here so a reader does not take the edge to mean "this host is executing the program". If the grid refuses the edge because `operating_system` declares edges (`INBOUND_EDGES` only), the change is one `OUTBOUND_EDGES` entry on `operating_system` in this release, tested before any data depends on it. | George ruled 2026-10-20, relayed by rampart-pg, that this use of `RUNS_PROGRAM` stands in for a missing official edge. Whether the grid accepts it was read (`operating_system.py` declares inbound only), not run. |

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-inventory-edges-1 | The Sentences Connect | Implemented | Each edge connects its declared source type to its declared target type and carries `tap.computing: runtime`. | `tests/test_software_inventory.py::TestEdges::test_the_sentences_connect` |
| req-computing-core-inventory-edges-2 | Wrong Direction Or Type Is Refused | Implemented | The reverse of each edge, and an edge of the wrong endpoint type, are refused wherever an endpoint type declares its edges (`host`, `package`, `source_package`, `library`, `operating_system`, `crypto_provider`). | `::TestEdges::test_the_wrong_way_round_or_wrong_type_is_refused`. The grid permits an edge when either the node's declaration or the edge definition allows each side, so `program`, which declares no edges, leaves its side open; the edge definition's `sources` is then a grant, not a restriction. |
| req-computing-core-inventory-edges-3 | References, Not Containment | Implemented | Retiring a host with `cascade="contained"` leaves the package, source package, operating system, library and provider reachable from it. | `::TestEdges::test_none_of_them_is_containment` |
| req-computing-core-inventory-edges-4 | Plain Identity, No Properties | Implemented | Each edge declares `identity: {discriminators: []}` (found again by type, source and target), has no `property_schema`, and carries `tap.computing: runtime`. | `::TestEdges::test_every_edge_declares_the_plain_identity_and_no_properties` |

### Program Identity
----
RID: `req-computing-core-program-identity`

Status: `Implemented`

A `program` is a **running instance**: the bundle of processes triggered by the execution of an executable on a host. The gunicorn instance on the web container is one running program, and its workers are processes (a future `process` type, not built). Two instances of gunicorn in two containers are two programs. Until this requirement `program` declared no natural key, so nothing could reference it (core's `resolve_identity` refuses a reference to a type that declares none). Ruled by George 2026-11-29 (regscale session Q148, Q151).

#### Implementation

`NATURAL_KEY = ("runs_on", "program_name", "path", "entry")`, all four columns.

| field | meaning |
| --- | --- |
| `runs_on` | The canonical reference of the node that runs this instance: the source of its `RUNS_PROGRAM` edge. Required. |
| `program_name` | The name of what is really running: `gunicorn` for `python -m gunicorn ...`, `tap-web` for the application gunicorn serves. Required, non-empty. |
| `path` | The executable that was executed: the binary, or the interpreter binary when an interpreter runs the program (`/usr/bin/python3.14`). `""` when not observed. |
| `entry` | What the interpreter runs: a script path (`/app/manage.py`) or a module (`-m gunicorn`). `""` when the executable is the program itself. |
| `name`, `version` | Display name and the version observed. Properties, not identity: an instance upgraded in place is the same instance. |

**The runner is a column, not a dimension.** The node that runs a program can be of any type: a container (a cloud plugin's container type, `computing_core__kubernetes_container`), a host, an operating system, or another program (gunicorn runs tap-web). `tap.computing.host` holds only a host's key, so it cannot name the others.

**The reference form.** `runs_on` is `{"type": <entity_type>, "key": {<entry>: <value>, ...}}` written as JSON with sorted keys, no whitespace (`separators=(",", ":")`) and non-ASCII kept (`ensure_ascii=False`). The key holds exactly the referenced type's `NATURAL_KEY` entries, a dimension entry under its entry name (`dimension:tap.computing.host_type`). It is the reference `fedramp_20x_vdr` writes on an exposure (`req-fedramp-20x-vdr-exposure-2`), so the two give one string for one node. `tap_plugin.computing_core.references.node_ref(entity_type, natural_key)` builds it, and `runner_ref(entity_type, natural_key)` builds it after checking the runner can be keyed. A host's is `{"key":{"dimension:tap.computing.host_type":"machine-id","stable_id":"..."},"type":"computing_core__host"}`. A program running a program nests: the inner program's `runs_on` is a value inside the outer reference's key.

**A runner that cannot be keyed is refused.** A program whose runner's type is not registered, declares no natural key, or is keyless cannot be keyed, and the write is refused naming the type. A runner is never named by its entity id: an id is local to one grid, and a key built on it would not join across grids or survive a reload. A reference whose key entries are not exactly the runner type's `NATURAL_KEY`, that holds a null, or that is not in the canonical spelling is refused too, so one runner has one spelling.

**The interpreter case.** For `python -m gunicorn --bind ...`, `path` is the interpreter, `entry` is `-m gunicorn` and `program_name` is `gunicorn`. Recording only the interpreter would lose what really indicates what is running; `entry` keeps it. Two scripts run by one interpreter in one container are two programs.

**No command line.** The full argv is not stored, neither as a field nor folded into `entry`. Arguments carry secrets (a `--password`, a token in a URL, a connection string), and this plugin removed its free-form fields because a verbatim record with no reader is "a place for secret material to collect" ([Model Catalog](#model-catalog)). `entry` is the script or module only, never its arguments, and the write enforces it: `entry` is accepted only as `""`, as one path made only of the characters `A-Z a-z 0-9 _ . ~ / + -` that does not begin with `-` (`/app/manage.py`, `bin/run-x.sh`), or as `-m ` followed by a dotted module name (`-m gunicorn`, `-m tap.wsgi`). Anything else (a space, a flag, an argument, `=`, `:`, `@`, `?`, `&`, `%`, a URL scheme: `python app.py --password x`, `password=secret`, `https://user:secret@example/db`) is refused with a message saying `entry` never holds arguments.

**Fixed once written.** `runs_on`, `program_name`, `path` and `entry` do not change on a stored row, as `network`'s name does not (`req-computing-core-network-3`): a program observed with a new path or under a new runner is a new instance, and the old one retires when its collector no longer observes it. The check is `Program.validate`, which calls `BaseModel.validate` first, so a base rule still applies.

**The edge matches the column.** A writer draws `RUNS_PROGRAM` from the node `runs_on` names. Nothing enforces that yet, as for host-scoped containment (#106).

**Reload, not upgrade.** A program row stored before this requirement has no runner, and which node ran it was never recorded, so its key cannot be filled in. Migration `0002_program_instance_key` therefore fails closed: its first operation, before any schema change, counts every `program` row (tombstoned ones included) and, if there is one, stops with an error telling the operator to reload the grid (pre-users ruling, 2026-11-13), as `fedramp_20x_vdr`'s `0002_exposures` does. On an empty table it does nothing, and the migration then adds the columns with an empty default. The reverse fails closed too: its last operation, which runs first on a rollback, refuses to drop `runs_on` and `entry` while any `program` row exists, because they are identity, and tells the operator to reload at the earlier version instead. It writes and deletes no grid rows: boot cannot delete them.

**Index.** The key's search index is core's generated `nk_computing_core__program`, a non-unique composite btree over the four columns, the same generated index every other keyed computing_core type has (`req-grid-entity-natural-key-12`, `-22`: keys are never unique). `runs_on` and `entry` are text columns with no length bound; every other computing_core key column is a bounded `CharField`. A btree index row has a size limit (about 2.7 KB), so a key whose four values together exceed it fails at insert. No length cap is set until George rules on one (open question below).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-program-identity-1 | Keyed By What Runs It | Implemented | `program` declares `NATURAL_KEY = ("runs_on", "program_name", "path", "entry")`; `runs_on` and a non-empty `program_name` are required on create. One name, path and entry under two runners is two programs; the same four values are found again as one. `version` is not in the key, so a changed version updates the instance. | `tests/test_program_identity.py::TestKey`. George 2026-11-29 (Q148, Q151). |
| req-computing-core-program-identity-2 | Canonical Runner Reference | Implemented | `runs_on` is the canonical reference of the runner, and `references.node_ref` builds it exactly as `fedramp_20x_vdr`'s `exposures.node_ref` does (sorted keys, compact separators, non-ASCII kept, key entries the runner type's `NATURAL_KEY`, dimension entries by entry name). A non-canonical spelling, a key with missing, extra or null entries, or a value that is not a reference is refused. | `::TestReference` |
| req-computing-core-program-identity-3 | Unkeyable Runner Refused | Implemented | A runner whose type is unregistered, declares no `NATURAL_KEY` or is keyless is refused with an error naming the type; `runner_ref` raises the same. No program is keyed by an entity id. | `::TestReference::test_an_unkeyable_runner_is_refused` |
| req-computing-core-program-identity-4 | Interpreter Entry, No Command Line | Implemented | `entry` holds what an interpreter runs and is `""` when the executable is the program. A write accepts only `""`, one path of the characters `A-Z a-z 0-9 _ . ~ / + -` not beginning with `-` (`/app/manage.py`, `bin/run-x.sh`), or `-m <dotted.module.name>` (`-m gunicorn`); arguments, flags, spaces, `=`, `:`, `@`, `?`, `&`, `%` and URLs (`python app.py --password x`, `password=secret`, `token=abc`, `https://user:secret@example/db`, `-m gunicorn --bind ...`) are refused on create and patch with a message that `entry` never holds arguments. The type has no field for the command line or arguments. | `::TestKey::test_an_interpreter_entry_is_identity`, `::test_an_entry_is_a_path_or_a_module`, `::test_arguments_and_flags_are_refused`, `::test_a_patch_cannot_slip_arguments_into_entry_either`, `::test_no_command_line_field` |
| req-computing-core-program-identity-5 | Key Fixed Once Written | Implemented | Patching `runs_on`, `program_name`, `path` or `entry` on a stored program is refused with "fixed once written"; `name` and `version` may change. The check extends `BaseModel.validate` (calls it first) rather than replacing it. | `::TestKey::test_the_key_is_fixed_once_written`, `::test_name_and_version_may_change`, `::test_the_whole_record_hook_extends_the_base_hook`, `::test_base_field_validation_still_applies` |
| req-computing-core-program-identity-6 | Migration Fails Closed | Implemented | Migration `0002_program_instance_key` first, before any schema change, refuses a database holding any `program` row, tombstoned included, with an error telling the operator to reload the grid; on an empty table it does nothing. Its reverse refuses the same way: a rollback over any `program` row stops before a column is dropped and says to reload rather than roll back. It writes and deletes no grid rows. | `::TestMigration`. Pattern: `fedramp_20x_vdr` `0002_exposures` (`refuse_old_shape_evaluations`). |

#### Open Questions

- Whether `runs_on` and `entry` get a length bound so an over-long key is refused with a clear message instead of failing at the btree index. Any cap needs George's ruling first; none is set.

### Package Dependencies
----
RID: `req-computing-core-package-dependency`

Status: `Implemented`

One edge records which package needs which, as an SBOM's `dependencies[].dependsOn` lists it. George ruled 2026-10-15 that the links become edges "for now": the tap-web SBOM carries 457 `dependsOn` entries over 129 components, and every one resolves to a listed component and to a package, none to itself (read 2026-10-15). The document lists seven npm packages twice or three times, once per path they were found at, and those are one node each, so the 457 entries are 450 distinct package pairs (read 2026-10-15).

#### Implementation

| edge | sentence | justification |
| --- | --- | --- |
| `REQUIRES_PACKAGE__computing_core` | `<package> REQUIRES_PACKAGE <package>` | the document's dependency graph. `DEPENDS_ON` would end in a preposition (`req-tap-plugin-edge-naming`), so the object noun is part of the slug |

A reference, not containment: a dependency outlives the package that named it, and none is in any model's `CONTAINMENT_EDGES`. The edge has no properties and declares the plain identity (`discriminators: []`); it carries `tap.computing: runtime`. A package is never drawn as requiring itself, and a `dependsOn` that names a library, a program or a component the document does not list is not drawn; the parser counts it in its report (`req-computing-core-sbom-parse-8`) instead of inventing an endpoint.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-package-dependency-1 | The Sentence Connects | Implemented | `REQUIRES_PACKAGE` connects a `package` to a `package`; the reverse and any other endpoint type are refused wherever an endpoint declares its edges. | `::TestEdges::test_the_sentences_connect`, `::test_the_wrong_way_round_or_wrong_type_is_refused` |
| req-computing-core-package-dependency-2 | Plain, Reference, Runtime | Implemented | The edge declares `identity: {discriminators: []}`, has no `property_schema`, carries `tap.computing: runtime`, and retiring a package leaves the packages it required reachable. | `::TestEdges::test_every_edge_declares_the_plain_identity_and_no_properties`, `::test_retiring_a_package_leaves_the_packages_it_required`, `::test_none_of_them_is_containment` |
| req-computing-core-package-dependency-3 | No Self-Edge | Implemented | A document listing a component as depending on itself yields no edge. | `tests/test_sbom_parse.py::TestSkipsAreCounted::test_a_component_depending_on_itself_yields_no_edge`, `::test_two_listings_of_one_package_are_one_node_so_a_link_between_them_is_a_self_edge`. |

### Program Root Package
----
RID: `req-computing-core-program-package`

Status: `Implemented`

An SBOM lists what an image holds and which package needs which (`REQUIRES_PACKAGE`). It does not say which program the image exists to run, so the grid can follow a package to the hosts that install it but not to the program that uses it. One edge closes the gap for the packages a program is built from: it names the program's **root package**, the package whose code is the program itself. The packages the program consumes are then everything reachable from the root along `REQUIRES_PACKAGE`. Read 2026-10-20 in the corpus document `tap-web-latest-arm64.cdx.json`: `tap` is a graph root (no component depends on it) and its closure along `dependsOn` is 43 pypi packages, so one edge to `tap` reaches the application's whole Python closure. The same document has no edge from a pypi component to an apk component (0 of 457), so a program's closure never includes system packages; those stay with the host that installs them, and a consumer that needs a rule for them applies its own (for example, the container's programs).

#### Implementation

| edge | sentence | justification |
| --- | --- | --- |
| `RUNS_PACKAGE__computing_core` | `<program> RUNS_PACKAGE <package>` | the package this program is. `RUNS_*` is the verb the neighbouring edges use (`RUNS_PROGRAM`, `RUNS_IMAGE`, `RUNS_OPERATING_SYSTEM`); the slug has two tokens, no modal and no trailing preposition (`req-tap-plugin-edge-naming`) |

The edge is a reference, not containment: a package outlives the program that names it, and the edge is in no model's `CONTAINMENT_EDGES`. It declares the plain identity (`discriminators: []`), has no `property_schema`, and carries `tap.computing: runtime`. Its source is `computing_core__program` and its target is `computing_core__package`. `program` declares no edges, so its side stays open; `package` already declares edges, so its `INBOUND_EDGES` gains the slug.

The edge states a root, not a closure. No edge is drawn from a program to a package it merely reaches through `REQUIRES_PACKAGE`, because that would be a second copy of the dependency graph. A program may have more than one root (a Python application and the interpreter package that runs it, say), and a package may be the root of more than one program.

Who draws it. The SBOM does not say which package is the program, so the parser (`req-computing-core-sbom-parse`) draws no `RUNS_PACKAGE` edge. Whoever knows the pairing draws it: a seed, a collector, or a person. Declaring the roots in the build, so that the generator states them in the signed document and the parser draws the edge, is the Backlog requirement `req-computing-core-program-package-declared`; it needs the parser to find the `program` node from the document, which this requirement does not settle.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-program-package-1 | The Sentence Connects | Implemented | `RUNS_PACKAGE` connects a `program` to a `package` and carries `tap.computing: runtime`; the reverse and any other target type are refused wherever an endpoint declares its edges. | As `req-computing-core-inventory-edges-2`: `program` declares no edges, so its side is a grant, not a restriction. |
| req-computing-core-program-package-2 | Plain, Reference, Runtime | Implemented | The edge declares `identity: {discriminators: []}`, has no `property_schema`, is in no model's `CONTAINMENT_EDGES`, and retiring a program leaves its root package reachable. | As `req-computing-core-package-dependency-2`. |
| req-computing-core-program-package-3 | A Root Is Not A Closure | Implemented | The plugin ships no edge, collector or parser output that draws `RUNS_PACKAGE` to a package only reachable through `REQUIRES_PACKAGE`. | A review item: the closure is a walk over the existing edge. |
| req-computing-core-program-package-4 | More Than One Root, And Shared Roots | Implemented | One program may draw the edge to several packages and one package may be the target of several programs; each pair is one edge. | Found again by type, source and target (the plain identity). |
| req-computing-core-program-package-5 | Registered In The Manifest | Implemented | The manifest registers the edge, its slug equals its file name, and `package` lists the slug in its `INBOUND_EDGES`. | |
| req-computing-core-program-package-6 | The Parser Draws None | Implemented | Parsing a document yields no `RUNS_PACKAGE` edge, and the parse report says nothing about one. | Until `req-computing-core-program-package-declared` lands. |

### Program Key Use
----
RID: `req-computing-core-program-key`

Status: `Implemented`

A program can read a key or a file that is not part of any package: a server's TLS private key and certificate, a signing key. No edge says so today. `GENERATES_FILE` says a file was produced by something, not that a program uses it, and `RUNS_PROGRAM` can only target a program. One edge says the program uses the key or file. George ruled 2026-10-20, relayed by rampart-pg, to add the edge and cut a release with `RUNS_PACKAGE` in the same release, after the Overview page's container interior needed to show gunicorn using the container's TLS key pair.

#### Implementation

| edge | sentence | justification |
| --- | --- | --- |
| `USES_KEY__computing_core` | `<program> USES_KEY <private_key \| public_key \| file>` | the program reads this key material or this file at run time. The slug is George's and rampart-pg's wording; its target also admits a `file` (a certificate or key held as a file), which the builder may reword if `req-tap-plugin-edge-naming` or review prefers; two tokens, no modal, no trailing preposition |

The edge is a reference, not containment: a key outlives the program that reads it, and the edge is in no model's `CONTAINMENT_EDGES`. It declares the plain identity (`discriminators: []`), has no `property_schema`, and carries `tap.computing: runtime`. Its source is `computing_core__program`; its targets are `computing_core__private_key`, `computing_core__public_key` and `computing_core__file`. `program`, `private_key`, `public_key` and `file` declare no edges (read 2026-10-20), so both ends are open and no model gains an `INBOUND_EDGES` or `OUTBOUND_EDGES` entry. The edge carries no key material and adds no field to any of the three target models.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-program-key-1 | The Sentence Connects | Implemented | `USES_KEY` connects a `program` to a `private_key`, a `public_key` or a `file` and carries `tap.computing: runtime`; the reverse is refused wherever an endpoint declares its edges. | As `req-computing-core-inventory-edges-2`: none of the four types declares edges, so the ends are grants, not restrictions. |
| req-computing-core-program-key-2 | Plain, Reference, Runtime | Implemented | The edge declares `identity: {discriminators: []}`, has no `property_schema`, is in no model's `CONTAINMENT_EDGES`, and retiring a program leaves the key or file reachable. | As `req-computing-core-package-dependency-2`. |
| req-computing-core-program-key-3 | Registered In The Manifest | Implemented | The manifest registers the edge and its slug equals its file name. | |
| req-computing-core-program-key-4 | One Release | Implemented | `RUNS_PACKAGE`, `USES_KEY` and the operating-system acceptance in `req-computing-core-runtime-edges-4` ship in one computing_core release. | George ruled 2026-10-20. |

### Module Modeling
----
RID: `req-computing-core-module`

Status: `Implemented`

A `module` is a unit of source code in a programming language: a Python package such as `tap_grid`, a Go package, a JavaScript module. A program loads modules, modules contain and import other modules, and a view of how a system is built (which parts it has, how big they are, what depends on what) draws them. Nothing in the grid names one today: `program` is a thing running, `library` and `package` are what a package manager or a build vendored in, and none says "this is the code of the application, and it is made of these parts". George ruled 2026-10-21 to add the type, as a common programming concept, and to give it a language. The playground's TAP internals spec of 2026-10-14 proposed it as `code_module` before any session needed it; this requirement takes the name `module`, and that spec follows.

#### Implementation

| field | meaning |
| --- | --- |
| `scope` | What the module belongs to: the name of the software unit that holds it, as that unit names itself (`tap`, `vuln_mosaic`). Identity. |
| `name` | The module's own name in its language's naming: a dotted path for Python (`tap_grid`, `tap_grid.gryphon`). Identity. |
| `language` | Required. The implementation language as a lower-case name of 1 to 32 characters (`^[a-z][a-z0-9+#.-]{0,31}$`), in the vocabulary `library.language` already uses (`c`, `python`, `rust`, `go`) and extended as needed (`javascript`, `typescript`, `java`, `shell`). |
| `path` | Where it sits, relative to the root of its scope (a directory or a file); never an absolute path. `null` means not observed. |
| `source_file_count` | The number of source files in the module, tests and generated files excluded, so a size can be drawn that means something. An integer of at least 0; `null` means not observed. |

The node records that a module exists, where, in what language and how large. It has no field that could hold source text, a function body or a secret, and a test fails if one is added. A module that has not been measured has `null` counts, never 0 (`req-computing-core-models`, three states).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-module-1 | Keyed By Scope And Name | Implemented | `computing_core__module` declares `NATURAL_KEY = (scope, name)`; both are required; the same name in another scope is another node. | |
| req-computing-core-module-2 | Language Is Required And Shaped | Implemented | `language` is required and must match `^[a-z][a-z0-9+#.-]{0,31}$`; an empty value, upper case or a longer name is refused. | The shape, not a closed list, because languages are open-ended; `library.language` has the same values. |
| req-computing-core-module-3 | Counts Are Three-State | Implemented | `source_file_count` is an integer of at least 0 or `null`; a negative or non-integer value is refused and `null` is stored as `null`. | |
| req-computing-core-module-4 | Path Is Relative | Implemented | A `path` that is absolute or contains `..` is refused. | |
| req-computing-core-module-5 | No Source Text | Implemented | The model has no field that holds source code, a function body or a secret, and a test fails if one is added. | Presence, never content, as `crypto_provider`. |
| req-computing-core-module-6 | Registered | Implemented | The model is registered in the manifest with a `FIELD_CRUD_SCHEMA` and a `FIELD_VALIDATION_SCHEMA`, every property described, and carries `tap.computing: runtime`. | |

### Module Edges
----
RID: `req-computing-core-module-edges`

Status: `Implemented`

Three edges connect modules to what loads them and to each other.

#### Implementation

| edge | sentence | justification |
| --- | --- | --- |
| `LOADS_MODULE__computing_core` | `<program> LOADS_MODULE <module>` | the running program loads this module's code. Parallel to `LOADS_LIBRARY`. |
| `CONTAINS_MODULE__computing_core` | `<package \| library \| module> CONTAINS_MODULE <module>` | the source unit holds this module: a package ships its modules, a module holds its submodules. |
| `IMPORTS_MODULE__computing_core` | `<module> IMPORTS_MODULE <module>` | this module's code imports that module. The one property, `import_count`, is the number of import statements. |

Each slug has two tokens, no modal and no trailing preposition (`req-tap-plugin-edge-naming`). `LOADS_MODULE` and `IMPORTS_MODULE` are references and carry `tap.computing: runtime`; `CONTAINS_MODULE` carries the same and is the only one placed in a model's `CONTAINMENT_EDGES` for `module`, because a submodule is part of its parent. `LOADS_MODULE` and `CONTAINS_MODULE` declare the plain identity (`discriminators: []`) and no `property_schema`. `IMPORTS_MODULE` declares the plain identity and a `property_schema` with one property, `import_count`, an integer of at least 1, described. `program`, `package` and `library` already declare or do not declare edges as before; where one declares edges, its `OUTBOUND_EDGES` gains the slug, and `module` declares all three.

An import is a fact about the code, not about a run, so `IMPORTS_MODULE` is drawn between the modules of one scope or across scopes alike. An import of a standard-library or third-party module is not drawn here: that is a package dependency (`REQUIRES_PACKAGE`), and a second copy of it would disagree.

Classes, functions and variables inside a module are Backlog (`req-computing-core-module-symbol`).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-module-edges-1 | The Sentences Connect | Implemented | Each edge connects the types named in its sentence and the reverse or any other type is refused wherever an endpoint declares its edges. | As `req-computing-core-inventory-edges-2`. |
| req-computing-core-module-edges-2 | Plain Identity | Implemented | `LOADS_MODULE` and `CONTAINS_MODULE` declare `identity: {discriminators: []}` and no `property_schema`; `IMPORTS_MODULE` declares the plain identity and a `property_schema` with `import_count` only. | |
| req-computing-core-module-edges-3 | Import Count Is Positive | Implemented | An `IMPORTS_MODULE` edge with an `import_count` below 1, or a non-integer, is refused; one pair of modules has one edge, whose count states the number of statements. | |
| req-computing-core-module-edges-4 | Only Containment Contains | Implemented | `CONTAINS_MODULE` is in `module`'s `CONTAINMENT_EDGES` and `LOADS_MODULE` and `IMPORTS_MODULE` are in no model's. | Retiring a program leaves its modules reachable. |
| req-computing-core-module-edges-5 | Registered In The Manifest | Implemented | The manifest registers the three edges and each slug equals its file name. | |
| req-computing-core-module-edges-6 | One Release | Implemented | `module` and its three edges ship in one computing_core release. | |

### SBOM Document
----
RID: `req-computing-core-sbom-document`

Status: `Implemented`

An `sbom_document` is the record that one SBOM existed: which bytes (by digest), which revision of which lineage, what it described, and who signed it. It is not the SBOM. The grid does not hold the document body; storing and serving the file is tap#1035, and until that lands the digest is how a copy held elsewhere is checked against the grid's record. George ruled the SBOM is not stored in the database (2026-10-15).

#### Implementation

| field | meaning |
| --- | --- |
| `content_digest` | SHA-256 of the document's exact bytes, lower-case hex. Identity, and the idempotency key: the same bytes are the same node. |
| `format`, `spec_version` | `cyclonedx` and the document's `specVersion` (`1.7`). SPDX is not read yet (`req-computing-core-sbom-parse-7`). |
| `serial_number` | The document's `serialNumber` (`urn:uuid:…`). With `subject_digest`, names the lineage. |
| `revision` | The document's `version`, an integer from 1. A rescan of one image is the next revision of the same lineage, so a later scan is a higher number, not a new unrelated document. |
| `subject_digest` | The digest of the artifact described (an image digest `sha256:…`), from the attestation subject or the document's own `metadata.component`; empty where neither names one. The parser takes the document's bytes only, so it reads `metadata.component` (the document's own `version` when that is a digest); an attestation subject is a caller's to supply. |
| `produced_at`, `generator` | `metadata.timestamp`, and the first tool as `name@version` (`syft@1.51.0`). |
| `component_count` | How many components the document lists. |
| `authenticated_source` | For an unsigned document its caller fetched itself from a system it authenticated to: that system (`req-computing-core-sbom-source-auth`). Empty otherwise. |
| `signer`, `verified`, `verification_note` | The identity of the verified signer, and whether verification ran. A check or a signer carries no control character or newline, and every pattern ends at the end of the string (a trailing newline is refused). The tri-state holds the ingest outcome: `verified` is `true`, `refused` is `false`, and both `not-observable` and `source-authenticated` are `null`, told apart by `authenticated_source` (`req-computing-core-sbom-source-auth`). `signer` is non-empty exactly when `verified` is `true` (a verified document names its signer). `verification_note` (up to 255 characters) is the one place a non-verified outcome says why: for a refused document it names the failing check (`signer-identity`, `subject-digest` or `predicate-type`) and is required; for a `null` it may give the reason; for a verified one it is empty. Verification happens in the caller against the signer trust list; this node records its outcome and does not decide it. A `refused` or `not-observable` document is recorded and never parsed; a `verified` or `source-authenticated` one is parsed (`req-computing-core-sbom-parse-10`). |

**Bounded values.** Every field is bounded to its column: `generator` 255, `spec_version` 16, `signer` 512, `subject_digest` `<algorithm>:<hex>` up to 160, `revision` and `component_count` up to 2147483647, and `produced_at` an RFC 3339 date-time with a zone (`20261015` is refused, because a column would parse it and a reader would misread it). A caller that has a value outside these leaves the field empty and says why; the node refuses it otherwise.

**Lineage and "current".** Documents sharing `(subject_digest, serial_number)` are one lineage; the current one is the highest `revision` among the documents with `verified` true and a `parse_status` other than `invalid` (`req-computing-core-file-format-record-9`). A refused or unchecked document (`verified` false or null) is kept but is never current and never supersedes a verified one, whatever its revision; a lineage with no verified document has no current one. All earlier revisions are kept (ruled 2026-10-15: the files are not in the database, so a retained row costs one node). Two different byte strings that claim the same `(serial_number, revision)` are two nodes, because their digests differ; the grid records the clash and does not pick between them.

**No membership edges.** A document does not draw an edge to each package it lists: that is about 190 edges per revision, repeated every night for no new fact. What a host installs is its `INSTALLS_PACKAGE` edges, and `source_document` on the package names the kind of document that last observed it. The cost is that "exactly what revision N listed" is answered from the file, not the grid.

**One edge.** `DESCRIBES_HOST__computing_core`: `<sbom_document> DESCRIBES_HOST <host>`, the host (a container image's `host` with `kind: container`) the document inventories. A reference, no properties, plain identity, `tap.computing: runtime`, not containment.

Dimension `tap.computing: runtime`. Natural key `(content_digest)`.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-sbom-document-1 | Keyed By Content Digest | Implemented | `computing_core__sbom_document` declares `NATURAL_KEY = (content_digest)`; the digest is required and must be 64 lower-case hex characters. | `tests/test_sbom_document.py::TestKeyedByContentDigest` |
| req-computing-core-sbom-document-2 | Same Bytes, One Node; Revisions Accumulate | Implemented | Ingesting the same bytes twice leaves one node. Ingesting a higher `revision` of the same lineage adds a node and leaves the earlier one. | `tests/test_sbom_document.py::TestRevisionsAccumulate` |
| req-computing-core-sbom-document-3 | Verified Is Three-State | Implemented | `verified` accepts `true`, `false` or `null` (not checked); `signer` is refused non-empty unless `verified` is `true`, and refused empty when it is. | `tests/test_sbom_document.py::TestVerifiedIsThreeState`, `::TestStrictShapes` |
| req-computing-core-sbom-document-4 | Describes A Host | Implemented | `DESCRIBES_HOST` connects an `sbom_document` to a `host`; the reverse and a package, an operating system or any other type as its target are refused; it declares the plain identity and no properties. A document declares no `INBOUND_EDGES` (an empty list would block every edge into it), so it accepts any edge whose own definition permits it; the one consequence is that `DESCRIBES_HOST` from one document to another is not refused by the grid. | `tests/test_sbom_document.py::TestDescribesHost`; the edge also in `tests/test_software_inventory.py::TestEdges` |
| req-computing-core-sbom-document-5 | No Document Body | Implemented | No column holds the document or its components, and a create carrying one is refused. | `tests/test_sbom_document.py::TestNoDocumentBody`. Sits beside `req-computing-core-models-7`. |
| req-computing-core-sbom-document-6 | Refusal Names Its Check | Implemented | A refused document (`verified` false) requires a non-empty `verification_note` (at most 255 characters); a verified one refuses a note; a `null` may carry one. | `tests/test_sbom_document.py::TestARefusedDocumentNamesItsCheck`. Feeds `req-cicd-sbom-22-9`: the failing check is named on the node, never dropped. |
| req-computing-core-sbom-document-7 | Current Is Verified Only | Implemented | `SbomDocument.current(subject_digest, serial_number)` returns the highest-`revision` document whose `verified` is `true` and whose `parse_status` is not `invalid`; a refused or unchecked document is never current, nor is a verified one that failed to parse (`req-computing-core-file-format-record-9`). | `tests/test_sbom_document.py::TestCurrentIsVerifiedOnly`. |

### SBOM Parser
----
RID: `req-computing-core-sbom-parse`

Status: `Implemented`

`parse_cyclonedx(data: bytes, *, host_id) -> SbomBatch` turns one CycloneDX JSON document into the grid's inventory: packages, libraries, source packages, the operating system, the `sbom_document` record and the edges between them. George ruled 2026-10-15 that SBOMs become the source of truth for packages and that this parser lives in computing_core, so any collector, action or other pipeline can call it; the github_core collector is its first caller, finding and downloading the document and handing over the bytes.

#### Implementation

**Pure.** The module (`tap_plugin/computing_core/sbom/`) imports no Django, opens no socket or file and reads no clock. Its caller supplies the bytes and the `host_id` of the host the document describes (the caller resolves it, as github_core resolves its own endpoints). The batch carries no entity id. The grid does not derive ids from keys: `Entity.id` is always an assigned UUIDv7 and a row is found again by its natural key (`tap_grid/natural_key.py`), so no Django-free derivation exists to call and the parser invents none. Every node row names itself by a batch-local `ref` (the grid's `identity_lock_key` over the type and its natural-key values, a label that never becomes an id) and carries its properties; every edge row names its endpoints by `from_ref` / `to_ref`, and the host by the `host_id` the caller gave. The GRIFT importer resolves each ref against the grid's natural key (`req-grid-import-grift-identity-3`), so the same bytes give the same batch on any machine and the same document imported twice is a replace, not a duplicate.

**Untrusted input.** The document is data from outside. Size, nesting depth and component count are capped; a document over a cap is refused with the cap named, not truncated. The size cap is 32 MiB (owner ruling Q120a, 2026-12-14; it was 8 MiB): real syft CycloneDX documents of 11 to 15 MB were refused at 8 MiB, and 32 MiB is about twice the largest. It is the bound on the parse itself, because `json.loads` builds the whole tree before anything can be counted. On syft-shaped CycloneDX the cost grows linearly with size (8 MiB 2.5 s and +88 MiB, 15 MiB 4.7 s and +171 MiB, measured 2026-12-14), so about 10 s and +350 MiB at the cap; a hostile shape costs more (30 MB of `{},` took 6 s and 1.36 GB, measured 2026-10-15). A string that cannot be written as UTF-8 (a lone surrogate from a `\ud800` escape) refuses the document, as does a repeated JSON key, `NaN` and an integer literal past the interpreter's digit limit.

**Wrong shapes and over-long values.** A field of the wrong shape (a `properties`, `licenses`, `dependencies` or nested `components` that is not a list) is ignored and the report says so; a nested `components` that is not a list is counted with the skipped components. A value longer than its column (name 255, version 128, purl 1024, ecosystem 32, `cpe` and `license` 512, `architecture` 32, library `source_url` and `path` 1024, operating-system id and version 64, `generator` 255, `revision` 2147483647) never reaches a row: a key field over its limit skips the component with the reason counted, any other field is left empty with a note. `metadata.timestamp` must be an RFC 3339 date-time with a zone, and `subject_digest` an `<algorithm>:<hex>` of at most 160 characters. Qualifiers: the scheme `pkg:` is read in any case (the purl is stored as given), a qualifier key is lower-cased, a key that appears twice is ignored altogether, a value that is not valid percent-encoded UTF-8 is ignored, and an `upstream` or origin that is not a package name is never used as a source package's name.

**Mapping.** A component is classified by its purl type, not by CycloneDX's `type`, because Syft types `uv` as `application` and the self-built provider as `library`:

| in the document | on the grid |
| --- | --- |
| purl type `apk`, `deb`, `rpm`, `pypi`, `npm`, `golang`, `cargo`, `gem`, `maven`, `nuget` | `package`: `ecosystem` is the purl type, `name`, `version`, whole `purl`, `architecture` from `arch=`, `cpe`, `cpe_candidates` from the repeated `syft:cpe23` properties that differ from `cpe`, `license` as an SPDX expression, `source_document` `sbom` |
| purl type `generic` or `github`, or no purl on a CycloneDX `library`, `framework` or `application` | `library` (built or vendored outside a package manager). `ecosystem` is the purl type (`generic` with no purl). `source_kind`, `source_url` and `path` come from the document's `tap:source_kind`, `tap:source` and `tap:path` properties when it carries them (the tap-web document does, for all three libraries); `source_kind` is null where it does not say or says something outside the vocabulary |
| any other purl type, or no purl on any other CycloneDX type | no node; counted in the report with its reason (`req-computing-core-sbom-parse-8`) |
| `type: operating-system` | `operating_system`: `os_id` from `syft:distro:id`, `version_id` from `syft:distro:versionID`, `build_id` empty |
| `syft:metadata:originPackage` (all 102 apk components carry it; the purl `upstream=` qualifier appears on the 54 whose origin differs from their name) | `source_package` of the package's ecosystem, the origin's name (the property, else the purl `upstream=` qualifier, else the package's own name), and the package's own version; `DERIVES_FROM_SOURCE_PACKAGE` for every apk package, a package that is its own origin included. Members of one origin do not always share a version (read 2026-10-15 from the corpus: `openssl` is 3.6.4-r8 and 3.6.5-r2, `postgresql-18` is 18.6-r4 and 18.6-r5), so 70 origin names give 72 source packages |
| an rpm's source RPM file name `NAME-VERSION-RELEASE.src.rpm` (or `.nosrc.rpm`): the purl `upstream=` qualifier, else Syft's `syft:metadata:sourceRpm` property (Syft writes both on every rpm that has one) | `source_package` of ecosystem `rpm`, `NAME` and `VERSION-RELEASE` (no epoch: the file name has none, so `gdbm-libs` `1:1.23-1.el9` derives from `gdbm` `1.23-1.el9`); `DERIVES_FROM_SOURCE_PACKAGE` from the package. A value that is not such a file name (a bare name, a name with fewer than two hyphen-separated parts after it) is noted and the next is tried; with none, no source package and no edge are drawn and the report notes it (computing-core-tap#139) |
| `dependencies[].dependsOn` | `REQUIRES_PACKAGE` (`req-computing-core-package-dependency`) |
| the whole document | `sbom_document` with `DESCRIBES_HOST` to `host_id`; the host also gets `INSTALLS_PACKAGE` to each package and `RUNS_OPERATING_SYSTEM` |

A library has no edge in the batch: the vocabulary has no host-to-library edge (`SHIPS_LIBRARY` runs from a package, `LOADS_LIBRARY` from a program, and the document names neither relation), so a library node is reachable only by its own key until a collector or a later edge says what ships or loads it. CycloneDX `bom-ref` is a handle inside one document and is used only to resolve `dependencies`; it is not stored. File hashes are not stored (3 of 192 components carry one in the tap-web document).

**Duplicates.** A component listed twice with one key is one node: a package's key is `(ecosystem, distro, name, version)` (req-computing-core-package-9), a library's `(ecosystem, name, version)`. If the copies carry different purls, the lexicographically smallest is kept and the report names the others, so the result does not depend on document order. An architecture or a release is not identity: a deb `curl@8` for `amd64` and for `arm64`, or under `distro=debian-12` and `debian-13`, is one package (the smallest purl is kept, `architecture` and `distro_release` are that purl's, and the report's `purl_conflicts` names both). A namespace is identity since 2026-12-13: a distribution package's namespace is its `distro`, and a language package's is part of its `name`, so `maven` `org.a/core@1` and `org.b/core@1` are two packages (George, Q96; before, they were one, and this paragraph said so).

**Fail closed.** A document the parser cannot read raises `SbomParseError` naming why. It never returns an empty batch, because an empty batch reads as "this host has no software".

**The corpus.** The test corpus holds the attested tap-web document itself, unmodified (image `sha256:a9149a88…`, `specVersion` 1.7, `serialNumber urn:uuid:90f083a0-…`, 192 components, Syft 1.51.0), so every number below is checkable. The rpm rows are checked against a second real document, also unmodified: Syft 1.18.1's CycloneDX 1.6 output for `almalinux:9` (`sha256:02df05719ef2…`) with `openssh-clients` and `openssh-server` installed (`tests/corpus/almalinux-9-openssh.cdx.json`, 165 rpm and 7 pypi components).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-sbom-parse-1 | Pure And Django-Free | Implemented | The `sbom` package imports with Django's modules blocked, and a call opens no socket or file. | `tests/test_sbom_parse.py::TestPureAndDjangoFree` (a subprocess with Django blocked by a meta-path finder, `open`, sockets and the clock replaced by refusals while the corpus is parsed; a second test proves the block fires). "Unset settings" is not "no Django": the test blocks the import. |
| req-computing-core-sbom-parse-2 | Deterministic | Implemented | Parsing the same bytes twice, and parsing a document with its components reordered, yields identical batches. | `tests/test_sbom_parse.py::TestDeterministic`. The document row is excluded when components are reordered, because its digest is over the bytes and the bytes changed. |
| req-computing-core-sbom-parse-3 | The Real Document | Implemented | The corpus document yields 102 apk, 71 pypi and 7 npm packages, 3 libraries (`openssl-fips-provider`, `uv`, `uvx`), 1 operating system (`wolfi` `20230201`), 72 source packages, 1 `sbom_document`, 450 `REQUIRES_PACKAGE` edges, and no unresolved reference. | `tests/test_sbom_parse.py::TestTheRealDocument`. Counts read 2026-10-15 from the document and now asserted by the test. The 72 source packages are the distinct `(origin name, version)` pairs of the 102 apk components; the 70 distinct `syft:metadata:originPackage` values are the count of names (two names, `openssl` and `postgresql-18`, are two versions each). The 7 npm packages are 15 components: seven packages are listed 2-3 times (the same purl under different `package-id`s), which `Duplicates` makes one node each. The 450 edges are the 457 `dependsOn` entries with those duplicates collapsed. The apk database read earlier counted 69 sources on an older image. |
| req-computing-core-sbom-parse-4 | Source Packages Are Drawn | Implemented | Every apk package draws `DERIVES_FROM_SOURCE_PACKAGE`; a package with no stated origin is its own origin. `libssl3` and `libcrypto3` (3.6.4-r8) resolve to one `openssl` 3.6.4-r8 source package, the same node, and NOT to the `openssl` 3.6.5-r2 source package that the `openssl` and `openssl-dev` packages resolve to; likewise `postgresql-18` resolves to two source packages (18.6-r4, 18.6-r5). | `tests/test_sbom_parse.py::TestSourcePackagesAreDrawn`, including `::test_the_two_origins_whose_members_do_not_share_a_version_are_two_nodes_each`, which pins `openssl` and `postgresql-18`. Corrected 2026-10-15: this row first said `libssl3`, `libcrypto3` and `openssl` resolve to one source package, on the claim that an origin's members share a version, which the corpus document contradicts. A join from a finding to a source package goes by origin name. |
| req-computing-core-sbom-parse-5 | Matching Fields Survive | Implemented | `libssl3` keeps its purl with `arch`, `distro` and `upstream`, its `cpe`, and its three `cpe_candidates`; `openssl-fips-provider` keeps its `cpe`. | `tests/test_sbom_parse.py::TestMatchingFieldsSurvive`. The reason: `req-computing-core-package-6`. |
| req-computing-core-sbom-parse-6 | Unreadable Is Refused, Not Empty | Implemented | A non-JSON body, a body over the size cap, one nested past the depth cap, and a document that is not CycloneDX each raise `SbomParseError`; none returns an empty batch. | `tests/test_sbom_parse.py::TestUnreadableIsRefusedNotEmpty`. |
| req-computing-core-sbom-parse-7 | CycloneDX 1.4 To 1.7 Only | Implemented | `specVersion` 1.4, 1.5, 1.6 and 1.7 parse; 1.3 and earlier and SPDX are refused naming the format. SPDX 3 is a later requirement. | `tests/test_sbom_parse.py::TestCycloneDxOneFourToOneSeven`. Syft v1.46+ can emit SPDX 3.0.1 and Grype 0.120.1 reads it; Trivy 0.76.0 reads CycloneDX 1.7 but not SPDX 3 (both read 2026-10-15). |
| req-computing-core-sbom-parse-8 | Skips Are Counted | Implemented | A component with no name or version, and a `dependsOn` that names a non-package or an unlisted component, are not silently dropped: the report lists each count with its reason. | `tests/test_sbom_parse.py::TestSkipsAreCounted`. |
| req-computing-core-sbom-parse-9 | Digest Over The Exact Bytes | Implemented | `sbom_document.content_digest` is the SHA-256 of the bytes passed in, not of a re-serialisation. | `tests/test_sbom_parse.py::TestDigestOverTheExactBytes`. |
| req-computing-core-sbom-parse-10 | Only A Vouched-For Document Is Parsed | Implemented | `parse_cyclonedx(data, host_id=, verification=)` requires a `Verification`; omitting it is a `TypeError`, a value that is not one is a `ValueError`, and a `verified` outcome parses (it sets `verified` true and `signer` on the row), as does `source-authenticated` (`req-computing-core-sbom-source-auth`, which leaves `verified` null). `refused` and `not-observable` raise `ValueError` before a byte of the body is read. A `verified` `Verification` must name a non-empty signer. | `tests/test_sbom_verification.py::TestOnlyAVerifiedDocumentIsParsed`, `::TestTheOutcomeMapsToTheTriState`. From `req-cicd-sbom-22-2`, `-22-9` and `-24-6`: there is no default, so no caller parses an unverified document by leaving an argument out. |
| req-computing-core-sbom-parse-11 | A Refused Document Is Still Recorded | Implemented | `record_document(data, verification=, subject_digest=)` returns a batch of exactly the `sbom_document` row and no other row, and no `DESCRIBES_HOST` edge: a refused or unchecked record is metadata only and is not reachable from the host (a verified, parsed document does get that edge). Nothing in the body is read or JSON-parsed (`req-cicd-sbom-24-6`): the row is the SHA-256 of the exact bytes, the caller's outcome (`verified` false for `refused`, null for `not-observable`), the failing check in `verification_note`, and the caller's `subject_digest`; `format` is `unknown`, `spec_version` and `serial_number` are empty, `revision` is 1, `component_count` is 0. A readable body and an unreadable one give the same row apart from the digest. A body that is not `bytes` or `bytearray` is a `TypeError`. A refused or unchecked document is never `current` (`req-computing-core-sbom-document-7`). | `tests/test_sbom_verification.py::TestARefusedDocumentIsStillRecorded`; through the importer `tests/test_sbom_import.py::TestARefusedDocumentIsRecordedOnTheGrid`. |
| req-computing-core-sbom-parse-12 | Rpm Source Packages Are Drawn | Implemented | An rpm package whose purl `upstream=` qualifier or `syft:metadata:sourceRpm` property is a source RPM file name draws `DERIVES_FROM_SOURCE_PACKAGE` to the `rpm` source package of that file's name and version-release. In the AlmaLinux document, `openssh-clients`, `openssh-server` and `openssh` share the one `openssh` `9.9p1-17.el9_9.alma.1` node, `curl-minimal` and `libcurl-minimal` share `curl`, and `gdbm-libs` (`1:1.23-1.el9`) derives from `gdbm` `1.23-1.el9`; 164 of its 165 rpm packages draw the edge to 117 source packages. `gpg-pubkey`, which states none, draws no edge, and the report notes it; nothing is refused. A value that is not a source RPM file name falls through to the next. The apk rows (`req-computing-core-sbom-parse-4`) are unchanged, and the round trip keeps the rpm edges, because the builder writes the purl whole. | `tests/test_sbom_parse.py::TestRpmSourcePackagesAreDrawn`, `tests/test_sbom_build.py::TestRoundTrip::test_rpm_source_packages_survive_through_the_source_rpm_upstream_qualifier`. George approved atc2's Q39 recommendations, c among them, on 2026-12-11 ("39 yes to all your recommendations"). Recommendation c: computing_core's SBOM parser records rpm binary-to-source, with a fallback to the binary's own name. computing-core-tap#139. |

### SBOM From An Authenticated Source
----
RID: `req-computing-core-sbom-source-auth`

Status: `Implemented`

Ruled by the maintainer 2026-11-09 on the proposal in pull request 71: the outcome is accepted; per-field provenance is enough to tell signed inventory from unsigned; the last writer wins; and no list of permitted callers is kept, only the definition of what qualifies.

Today the parser reads a document only when its caller says a signature was verified and names the signer (`req-computing-core-sbom-parse-10`). That is right for a document anyone could have attached to a build. It leaves out a second kind of document: one a scanner of record produced itself and serves from its own API, to a caller that logged in. Anchore's SBOMs are that kind. They carry no signature, so today they are recorded and never parsed, and the packages inside every scanned image never reach the grid.

This adds a fourth ingest outcome beside `verified`, `refused` and `not-observable`: `source-authenticated`. It means: no signature was checked; the caller fetched these bytes itself, from a system it authenticated to, over a channel that authenticated that system back. Such a document is parsed. It is never recorded as verified.

#### Implementation

**What qualifies.** The caller decides, as it decides a verification today, and must be able to say all three:

1. It fetched the bytes itself from the source's own API in this run. A file handed to it, found in a bucket or attached to an artifact does not qualify.
2. It authenticated to the source with a credential the operator provisioned.
3. The transport authenticated the source: TLS with certificate verification on. A plain `http` fetch does not qualify, because nothing then ties the bytes to the source, and such a document is `not-observable`, unless the installation has opted in (below).

**The transport is stated, and plain http is the installation's call (George, Q97, 2026-12-13).** "Make tls an optional setting in the computing_core plugin that can be called with a variable." Until then condition 3 was a rule on each caller that computing_core could not see. Now the caller states it: `Verification` carries `transport`, `tls-verified` or `plaintext`, required with `source-authenticated` and refused with every other outcome, with no default (req-computing-core-sbom-source-auth-8). computing_core decides what it accepts. The installation variable `TAP_COMPUTING_CORE_SBOM_PLAINTEXT_SOURCES` is `refuse` or `allow`. Unset is `refuse`, the rule before the switch, so the security rule stays on unless someone turns it off. Any other value, the empty string included, stops startup instead of reading as either answer. It is an environment setting because it is a server's security posture, read by the server (Q88b), not something a run configuration may flip. With `refuse`, `parse_cyclonedx` and `record_document` refuse a `plaintext` source-authenticated outcome before reading a byte, and the caller records the document `not-observable` as before. With `allow`, the document is parsed like a `tls-verified` one, and nothing is silent: the document row's `authenticated_transport` says `plaintext`, and the parse report's `authenticated_transport` lets the caller warn (req-computing-core-sbom-source-auth-9). A plaintext document is still never `verified` and never current. A caller plugin has its own per-run setting for whether to ask (anchore: `sbom.plaintext_sources`); it takes effect only where the installation allows it.

**The outcome.** `Verification(outcome="source-authenticated", source=...)`. `source` is required and names the system the bytes came from in the caller's own stable terms (for Anchore, the scanner key: the API root and the account). It is at most 512 characters with no control character. `signer` and `check` must be empty. The existing three outcomes refuse a `source`.

**On the document row.** One new field, `authenticated_source` (string, up to 512, empty by default), holding that `source`. The rules:

| outcome | `verified` | `signer` | `authenticated_source` | `verification_note` |
| --- | --- | --- | --- | --- |
| `verified` | `true` | required | empty | empty |
| `refused` | `false` | empty | empty | the failing check, required |
| `not-observable` | `null` | empty | empty | optional |
| `source-authenticated` | `null` | empty | required | empty |

`verified` stays `null` because no verification ran, which is what null already means. The new field is what tells a document that came from a system of record from one nobody could vouch for. A reader never has to parse a note to tell them apart. The alternative, a new value in `verified` or a fourth state on it, was rejected: every existing reader treats `true` as "a signature was checked", and that must stay true.

**The parser.** `parse_cyclonedx` accepts `verified` or `source-authenticated` and refuses the other two as today. There is still no default: a caller cannot reach the parser without constructing a `Verification`, and nothing constructs a `source-authenticated` one except a caller that wrote that word. The parse itself, its caps and its report are unchanged. The 32 MiB size cap applies: a larger document is refused with the cap named, and its caller records it without parsing.

**The vulnerability reader stays signature-only.** `parse_cyclonedx_vulnerabilities` keeps refusing everything but `verified` (`req-computing-core-sbom-vulns-2`). A scanner of record reports its findings through its own API; reading them a second time out of its SBOM under a weaker claim adds nothing.

**Recording without parsing.** `record_document` accepts `source-authenticated` as well as the two it accepts now, so a caller can record a document from an authenticated source that it does not parse (a format the parser does not read, or one over the cap). It sets `authenticated_source` and reads nothing of the body, as today.

**"Current" does not change.** `SbomDocument.current()` returns the highest revision among documents with `verified` true (skipping one whose `parse_status` is `invalid`, `req-computing-core-file-format-record-9`), and a source-authenticated document is never current (`req-computing-core-sbom-document-7`). A scanner's document and a build's signed attestation of the same image carry different serial numbers, so they are different lineages and neither supersedes the other. No "latest from any source" helper is added until a consumer needs one.

**What the parsed rows claim.** A source-authenticated parse writes the same package, library, source-package and operating-system rows and the same `INSTALLS_PACKAGE` edges as a verified one. The grid then holds inventory from both kinds of document on the same shared nodes. What says which is which is the batch that wrote each field (the grid's per-field provenance) and the document row the batch carries. No row is marked "unsigned" on its own.

#### Ruled

1. **Per-field provenance is the record of which document asserted what.** A document draws no edge to the packages it lists, so "which packages on this host were ever asserted by a signed document" is answered from the batch that wrote each field, not from a query over nodes. No mark is put on the `INSTALLS_PACKAGE` edge or on the package.
2. **The last writer wins.** A source-authenticated parse may replace a field a verified parse set, and the reverse. Both describe the same package. Protecting one from the other would need a write that yields to an existing value, which the grid does not have (`unified-systems-com/tap#1172`).
3. **No list of permitted callers.** The gate is not a security boundary: a plugin on the grid can stage package rows in its own batch without the parser. The gate stops a caller parsing untrusted bytes by accident. What is kept is the three-part definition under "What qualifies", because it is what `authenticated_source` means, and every row names the system that claimed it.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-sbom-source-auth-1 | A Fourth Outcome | Implemented | `Verification` accepts `source-authenticated` with a required `source` and refuses a `signer` or `check` with it; the other three outcomes refuse a `source`. | |
| req-computing-core-sbom-source-auth-2 | Parsed, Never Verified | Implemented | `parse_cyclonedx` parses a `source-authenticated` document; its row has `verified` null, `signer` empty and `authenticated_source` set. `refused` and `not-observable` are still refused before a byte is read. | Amends `req-computing-core-sbom-parse-10`. |
| req-computing-core-sbom-source-auth-3 | The Row Is Strict | Implemented | `authenticated_source` is non-empty only with `verified` null and an empty `signer` and note, and is never only whitespace; a create that breaks the table above is refused. | Amends `req-computing-core-sbom-document-3`. |
| req-computing-core-sbom-source-auth-4 | Never Current | Implemented | A source-authenticated document is never returned by `SbomDocument.current()`. | Restates `req-computing-core-sbom-document-7`, with a test for this outcome. |
| req-computing-core-sbom-source-auth-5 | Vulnerabilities Stay Signature-Only | Implemented | `parse_cyclonedx_vulnerabilities` refuses a `source-authenticated` document. | |
| req-computing-core-sbom-source-auth-6 | Recorded Without Parsing | Implemented | `record_document` accepts `source-authenticated`, sets `authenticated_source`, and reads nothing of the body. | Amends `req-computing-core-sbom-parse-11`. |
| req-computing-core-sbom-source-auth-7 | Plain Transport Does Not Qualify | Implemented | A document fetched without verified TLS is recorded `not-observable`, unless the installation allows plaintext sources (-9). | Until 2026-12-13 a rule on each caller that computing_core could not see; since Q97 it is checked here (-8, -9). |
| req-computing-core-sbom-source-auth-8 | The Transport Is Stated | Implemented | `Verification(outcome="source-authenticated")` requires `transport`, `tls-verified` or `plaintext`, with no default; every other outcome refuses one. The document row's `authenticated_transport` holds it, set exactly when `authenticated_source` is, and the parse report carries it. | `tests/test_sbom_plaintext_sources.py`. Migration `0008_sbom_document_transport`; rows written before it hold an empty transport and are refused on their next write (reload, not migrate). |
| req-computing-core-sbom-source-auth-9 | Plain Http Is The Installation's Call | Implemented | `TAP_COMPUTING_CORE_SBOM_PLAINTEXT_SOURCES` is `refuse` or `allow`; unset is `refuse`; any other value stops startup. Under `refuse`, `parse_cyclonedx` and `record_document` refuse a `plaintext` source-authenticated outcome, naming the variable. Under `allow`, the document is parsed and its row and report say `plaintext`. The row enforces it too: under `refuse` no write path creates a document row with `authenticated_transport` `plaintext`, changes a row's transport to it, or writes to a row stored as plaintext: a row recorded from a plaintext source under `allow` is read-only while the installation refuses plaintext, whatever the write would change, until plaintext is allowed again or the grid is reloaded (George, Q100a, 2026-12-13; an exception for unchanged rows was tried and leaked twice in review). | `tests/test_sbom_plaintext_sources.py`. George, Q97, 2026-12-13. The row gate: review round 1 on computing-core-tap#145 (Codex). |

### SBOM Vulnerabilities
----
RID: `req-computing-core-sbom-vulns`

Status: `Implemented`

`parse_cyclonedx_vulnerabilities(data: bytes, *, verification) -> VulnerabilityBatch` reads the `vulnerabilities[]` of a CycloneDX document that CI has scanned: revision 2 and later of an image's SBOM (the same `serialNumber`, `version` + 1), signed by `sbom-vulnerability-evidence.yml` (tap `req-cicd-sbom-17` to `-20`, `-32`). Revision 1 is packages only. George ruled 2026-10-19 that computing_core performs this logic and that github_core calls it to write the compliance vocabulary, so the reader returns neutral records and imports nothing from `compliance_core`: a plugin that owns a vocabulary maps the records to it, and this one takes no sideways dependency.

#### Implementation

**What the document carries (read 2026-10-19 from the verified revision 2 of `ghcr.io/unified-systems-com/tap-web@sha256:a9149a88…`, 94 entries, 27 distinct ids).** One entry per (canonical vulnerability id, component), by tap `req-cicd-sbom-18-3`. `id` is the CVE id, else the GHSA id the scanner named; `references[]` holds every other id. `affects[].ref` is the `bom-ref` of the document's own component (tap `req-cicd-sbom-18-9`); the reader resolves it against the document and never against a scanner's refs. `ratings[]` holds CVSS (`method` `CVSSv31`, `CVSSv4`, ... with `source`, `score`, `vector`), the SSVC assessment (`method` `SSVC`), the KEV listing (`CISA KEV Catalog`) and EPSS (`FIRST`, `justification` `EPSS`). `properties[]` carries `tap:kev:*`, `tap:epss:*`, `tap:ssvc:*`, `tap:cve-record:*` and `tap:fix:*`, each from the source CI fetched that run. `tools.components` names the detecting tool (`grype` `0.120.1`). `metadata.properties` carries the KEV catalog stamp, the scanner database build time and `tap:revision:previous-content-digest`.

**Revision 3 adds the record's identity facts (read 2026-10-19 from the verified revision 3, serial `urn:uuid:90f083a0-…`, 94 entries).** Each entry now carries `published` (the CVE record's `datePublished`, else the advisory's `published_at`), `updated`, a `description` filled from Grype, else the CVE record, else the advisory, `advisories[]` (`{title, url}`: `CVE Record` and/or `GitHub Advisory`) and the property `tap:title` (the record's title, else the advisory's, cut by CI at 100 characters with a trailing `...`). The 24 GHSA-only entries are filled from their advisories. A revision 2 document has none of these, so they stay `None` there.

**What it still does not carry, so stays `None`.** An entry with no `tap:ssvc:*` (the 24 GHSA-only ids have no CVE record, so no SSVC and no EPSS) and, unless the scanner listed CWEs, no CWE. A KEV answer of `not-observed`, or no `tap:kev:listed` property, is `Kev` of `None`, never `listed=False`. `source.url` is the scanner's own data source and is kept as `source_url`, never as the record URL.

**Mapping.**

| in the document | in the record |
| --- | --- |
| entry `id` | `VulnerabilityRecord.vuln_id`; the entry's `references[].id` are `aliases` (`()` when it lists none) |
| entry `description` | `description` (first non-empty, entries ordered by their first `affects` ref; the precedence is CI's) |
| `tap:title` | `title` |
| `published` | `published_at` (an RFC 3339 date-time with a zone, else `None` with a note) |
| `advisories[]` | `advisories`; `record_url` is the `CVE Record` link, else the first other advisory link (a GHSA-only id's record is its advisory), else `None` |
| `ratings[]` with a CVSS `method` | `cvss`: the newest CVSS version listed, its highest score, then the lowest source name; `version` from the method (`CVSSv31` is `3.1`), `source` the rating's source name |
| `cwes[]` | `cwes` as `CWE-<n>`; `()` only when `tap:cve-record:status` is `observed`, else `None` |
| `tap:ssvc:*` | `ssvc` (exploitation, automatable, technical impact, assessed-at, version) |
| `tap:kev:listed` and `tap:kev:*` | `kev`: `listed` true/false/`None`; the catalog version of a `false` answer is the document's `tap:kev:catalog-version` |
| the `FIRST` rating and `tap:epss:*` | `epss` (score, percentile, date) |
| `updated`, else `tap:cve-record:date-updated` | `record_updated_at` |
| `affects[]` | one `VulnerabilityMatch` per (vulnerability, component node); `component` is the natural key of the node `parse_cyclonedx` makes from that component |
| `tap:fix:versions`, `tap:fix:state` | `fixed_versions` (`()` for `not-fixed` or `wont-fix`, `None` when unknown), `fix_state` |
| `analysis.state` | `analysis_state`; `resolved`, `resolved_with_pedigree`, `false_positive` and `not_affected` make `exposed` false |
| `tools.components` | each match's `detectors`, and the batch's `detectors` |

**Component identity is `parse_cyclonedx`'s.** The kind and natural key of a component come from one function, `classify_component`, which `parse_cyclonedx` also calls to build its nodes, so a match cannot name a node the parser would not make. A package is keyed `(ecosystem, distro, name, version)`, a library `(ecosystem, name, version)`, an operating system `(os_id, version_id, build_id)`. Both readers take the distribution fallback from the same document (req-computing-core-package-10), so they key a package alike. `ComponentKey.entity_type` and `.key` are what a caller hands the grid to find the row (a GRIFT edge endpoint by `from_key`).

**Absent is not empty.** A document with no `vulnerabilities` key was never scanned and is refused with `SbomParseError`; `"vulnerabilities": []` was scanned and returns an empty batch. Inside a record, `None` is not said and an empty value is looked-and-found-none.

**Several entries for one id.** The facts about an id belong to the id, so its entries should agree. Where they do not, ratings are pooled, a KEV listing wins over its absence, every other fact is the first in ref order, and the report names the disagreement.

**Same guarantees as `parse_cyclonedx`.** Pure and Django-free; only a `verified` outcome is read (`TypeError` without one, `ValueError` for any other, before a byte is read); the size, depth and component caps apply, plus a cap of 100,000 entries; the digest is over the exact bytes and equals the `sbom_document` row's `content_digest`; equal input gives equal output; every skipped entry or `affects` is counted with its reason.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-sbom-vulns-1 | Pure And Django-Free | Implemented | The reader imports with Django's modules blocked and a call opens no socket or file and reads no clock. | `tests/test_sbom_vulnerabilities.py::TestPureAndDjangoFree`, through the same blocking probe as `req-computing-core-sbom-parse-1`. |
| req-computing-core-sbom-vulns-2 | Only A Verified Document Is Read | Implemented | `verification` is required: omitting it is a `TypeError`, a value that is not a `Verification` or an outcome other than `verified` is a `ValueError` raised before a byte of the body is read. | `tests/test_sbom_vulnerabilities.py::TestOnlyAVerifiedDocumentIsRead`. The gate is `require_verified`, the function `parse_cyclonedx` calls. |
| req-computing-core-sbom-vulns-3 | Never Scanned Is Refused, Scanned Clean Is Empty | Implemented | A document with no `vulnerabilities` key raises `SbomParseError`; one with `"vulnerabilities": []` returns a batch with no records and no matches. A non-array value is refused. | `tests/test_sbom_vulnerabilities.py::TestNeverScannedIsRefusedScannedCleanIsEmpty`. Revision 1 of the tap-web document is the real never-scanned case. |
| req-computing-core-sbom-vulns-4 | A Match Names A Node The Parser Makes | Implemented | Every match's `ComponentKey` is the key of a package, library or operating-system node that `parse_cyclonedx` emits for the same bytes; the kind and key come from the shared `classify_component`. | `tests/test_sbom_vulnerabilities.py::TestAMatchNamesANodeTheParserMakes`, over all 94 matches of the real document. |
| req-computing-core-sbom-vulns-5 | The Real Document | Implemented | Revision 2 of the tap-web document (`serialNumber urn:uuid:90f083a0-…`, image `sha256:a9149a88…`) yields 27 vulnerability records, 94 matches (81 on packages, 13 on libraries), one detector (`grype` `0.120.1`), nothing skipped, and the document facts (revision 2, produced `2026-10-16T19:30:31Z`, previous digest `sha256:e96d02cd…`). | `tests/test_sbom_vulnerabilities.py::TestTheRealDocument`. Counts read 2026-10-19 from the document and asserted by the test. |
| req-computing-core-sbom-vulns-6 | Absent Is Declared, Never Invented | Implemented | A record keeps `None` for every fact the document does not carry: a GHSA-only record has no SSVC or EPSS; an entry with no `FIRST` rating has no `epss`; revision 2, which predates `published`, `tap:title` and `advisories[]`, yields `None` for `title`, `published_at` and `record_url`. `kev` is `None` for `not-observed` and `listed=False` only when the catalog was read. | `tests/test_sbom_vulnerabilities.py::TestAbsentIsDeclaredNeverInvented`. |
| req-computing-core-sbom-vulns-7 | One CVSS Rule | Implemented | Of the CVSS ratings an id carries, the record holds the newest version, its highest score, ties to the lowest source name; a record with no CVSS rating has `cvss` `None`. | `tests/test_sbom_vulnerabilities.py::TestOneCvssRule`. The rule reads the document only. |
| req-computing-core-sbom-vulns-8 | KEV And Fix Are Read As Published | Implemented | A listed entry yields its date added, due date, required action, ransomware use and catalog version; dates that are not `YYYY-MM-DD` are left `None` with a note. `fixed_versions` is the sorted list, `()` for `not-fixed`/`wont-fix`, `None` when unknown. | `tests/test_sbom_vulnerabilities.py::TestKevAndFixAreReadAsPublished`. Synthetic entries: the real document lists no KEV vulnerability. |
| req-computing-core-sbom-vulns-9 | Skips Are Counted | Implemented | An entry with no id or an id over 128 characters, an `affects` naming no listed component, one naming a component that becomes no node, and one listing no affected version are not dropped silently: the report counts each with its reason. | `tests/test_sbom_vulnerabilities.py::TestSkipsAreCounted`. |
| req-computing-core-sbom-vulns-10 | Deterministic | Implemented | The same bytes twice, and the same document with its entries and components reordered, give identical batches apart from the document digest. | `tests/test_sbom_vulnerabilities.py::TestDeterministic`. |
| req-computing-core-sbom-vulns-11 | Unreadable Is Refused, Not Empty | Implemented | A non-JSON body, one over the size cap, a document that is not CycloneDX and one with more entries than the cap each raise `SbomParseError`. | `tests/test_sbom_vulnerabilities.py::TestUnreadableIsRefusedNotEmpty`. |
| req-computing-core-sbom-vulns-12 | Digest Over The Exact Bytes | Implemented | `DocumentInfo.content_digest` is the SHA-256 of the bytes passed in and equals the `content_digest` of the `sbom_document` row `parse_cyclonedx` makes from them. | `tests/test_sbom_vulnerabilities.py::TestDigestOverTheExactBytes`. |
| req-computing-core-sbom-vulns-13 | Entries Of One Id Are Pooled, Disagreement Is Named | Implemented | Where the entries of one id disagree on description, SSVC, EPSS or KEV, the first (a KEV listing over its absence) is kept and a report note names the id and the fact. | `tests/test_sbom_vulnerabilities.py::TestEntriesOfOneIdArePooled`. |
| req-computing-core-sbom-vulns-14 | A VEX Statement Is Carried | Implemented | An entry with `analysis.state` `not_affected`, `false_positive`, `resolved` or `resolved_with_pedigree` yields a match whose `exposed` is false; any other state or none leaves it true. | `tests/test_sbom_vulnerabilities.py::TestAVexStatementIsCarried`. The CI workflow writes no `analysis` today; the field is read so a later VEX revision is not mistaken for an open finding. |
| req-computing-core-sbom-vulns-15 | Title, Publication Time And Record Link | Implemented | Over the real revision 3: all 27 records have a `title`, a `published_at` and a `record_url`; a CVE id's `record_url` is its `CVE Record` link and a GHSA-only id's is its `GitHub Advisory` link; every advisory link is kept in `advisories`; `record_updated_at` is the entry's `updated`. A `published` that is not an RFC 3339 date-time is `None` with a note. | `tests/test_sbom_vulnerabilities.py::TestTitlePublicationAndRecordLink`. |

### SBOM Builder
----
RID: `req-computing-core-sbom-build`

Status: `Implemented`

`build_cyclonedx(packages, libraries, operating_system, *, requires=()) -> bytes` is the parser run backwards (`requires` is the optional list of `(package key, package key)` pairs that become `dependencies`, because `REQUIRES_PACKAGE` edges are not package properties; the inputs are mappings of the node properties, so the function stays Django-free): it turns packages on the grid into a CycloneDX document a scanner can read. It exists for the Grype plugin, which builds a document from what the grid says is deployed, scans it, and writes the findings back onto the same packages. The document is a throwaway input; it is not stored (tap#1035), and the caller chooses which packages go in (every package a host installs, say).

#### Implementation

**CycloneDX 1.6.** Every reader tried takes 1.6. Trivy 0.70.0 could not decode 1.7 ("invalid specification version", the cause of tap#1036), and Grype read the 1.6 documents built for the measurement above.

**What it writes.** Per package: `type: library`, `name`, `version`, the whole `purl`, `cpe`, and each `cpe_candidates` entry as a `syft:cpe23` property, because Grype reads those (the build in the table above recovered all 91 findings with them and 89 without). Libraries are included, since the provider matches on its CPE alone. The operating system goes in as an `operating-system` component with `syft:distro:id` and `syft:distro:versionID`. `REQUIRES_PACKAGE` becomes `dependencies`. `bom-ref` is the purl where there is one and a deterministic handle where there is not.

**What it never does.** It writes nothing to the grid and nothing to disk, and the same inputs give the same bytes. Two input rows with one key (`(ecosystem, distro, name, version)` for a package; a library has no `distro`) are one component (the one with the smallest purl is written). A package the grid holds with no `purl` is written with a minimal `pkg:<ecosystem>/<distro>/<name>@<version>` (no `<distro>` segment for `none`; a language package's `name` splits into its namespace segments), or a reader could not tell its package manager or its distribution, and it carries no `upstream=`, so a package with no `purl`, or one whose purl lacks `upstream=`, comes back from a round trip as its own origin rather than under the source package the grid drew for it. The output is ASCII.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-sbom-build-1 | The Matching Fields Are Emitted | Implemented | The output carries each package's whole purl, `cpe`, every `cpe_candidates` entry as `syft:cpe23`, the libraries, and the operating system's distro properties. | `tests/test_sbom_build.py::TestTheMatchingFieldsAreEmitted`. |
| req-computing-core-sbom-build-2 | Round Trip | Implemented | `parse(build(parse(corpus)))` yields the same packages, libraries, source packages and edges as `parse(corpus)`. | `tests/test_sbom_build.py::TestRoundTrip`. The source-package edges survive through the `upstream=` qualifier, so the builder must write it; a package with no purl or no `upstream=` loses its source package on the round trip (it comes back as its own origin; see Builder, what it never does). |
| req-computing-core-sbom-build-3 | The Scanner Agrees | Implemented | Grype run on the built document matches the same 91 findings over 27 vulnerability ids as on the corpus document. | **CI skips this test**: it needs a Grype binary and a vulnerability database (`GRYPE_BIN` or `grype` on PATH; it sets `GRYPE_DB_AUTO_UPDATE=false`), which the plugin CI does not have. The evidence for the Implemented status is the hand run on 2026-10-15, not a CI result. `tests/test_sbom_build.py::TestTheScannerAgrees`. Run by hand 2026-10-15 with Grype v0.120.1 (database built 2026-10-15T06:30Z) on the corpus and on the built document: 91 matches over 27 vulnerability ids on each, none missing and none extra. The test compares the two matches sets rather than asserting 91, because the database moves. |
| req-computing-core-sbom-build-4 | Throwaway And Deterministic | Implemented | The function performs no database write and no file write, and two calls on the same inputs return identical bytes. | `tests/test_sbom_build.py::TestThrowawayAndDeterministic`. |

### SBOM Document As A Format Record
----
RID: `req-computing-core-file-format-record`

Status: `Implemented`

A held file's grid representation is core's (tap `specs/spec-tap-file-store.md`, ruled 2026-11-17):
`tap_file`, its directories, and `FILE_CONTENTS`, the edge from a `tap_file` to its format record.
This plugin declares none of them. What it owns is the format record for the format it understands,
`sbom_document`, and it does not require the file store (ruled 2026-11-19): requiring it would force a
files directory on every instance that uses this plugin.

- **The store is optional.** The manifest declares no `[file_store]` table. The SBOM library stays
  pure (`req-computing-core-sbom-parse-1`), so it never holds a file itself. A caller that held
  the document's bytes in the file store passes the `tap_file`'s entity id as `held_file_id` to
  `parse_cyclonedx`, `record_document` or `record_parse_failure`. The batch then carries one
  `FILE_CONTENTS` edge from that file to the document, whose `sha256` is the document's
  `content_digest`. Core refuses an edge whose digest is not the file's. A caller with no store
  passes nothing, and the document is recorded the same with no edge. Such an instance keeps what
  was parsed from an SBOM and not the document itself, which stays out of the database (ruled
  2026-10-15).
- **Parsing is not authentication.** Whether a document parsed and whether it was vouched for are
  separate facts, and a correctly signed document can be malformed. `verified`, `signer`,
  `verification_note` and `authenticated_source` keep their meaning. Two fields record the parse:
  `parse_status` (`valid`, `invalid`, or null for not checked) and `parse_note` (at most 255
  characters, the failed check, required when invalid and empty otherwise). `parse_cyclonedx` sets
  `valid`. `record_document` leaves it null, since the body is not read. `record_parse_failure`
  records a verified or source-authenticated document whose parse raised as `invalid`, with the
  failed check. Neither field changes the other.
- **An unparseable document is never current** (ruled 2026-11-28, file-system Q21). `SbomDocument.current()`
  skips a document whose `parse_status` is `invalid`, so a signed but unparseable SBOM never supersedes
  one that parsed. `valid` and null both stay eligible, so a row recorded before these fields existed
  (null) keeps its standing and no existing row changes.
- **A format record describes bytes, not a file.** `sbom_document` is keyed by its content digest, so
  two files holding the same bytes share one record. A record is never changed to follow a file
  whose bytes were replaced; core's holding helper removes the replaced file's edge
  (tap `req-tap-files-hold-9`).

Criteria `-1`, `-2` and `-7` of the earlier draft (the edge's declaration, one record per file, a
shared record surviving a replacement) are core's now: tap `req-tap-files-format-record` and
`req-tap-files-hold`.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-file-format-record-3 | SBOM Joined | Implemented | Importing the batch of an SBOM held in the store, with its `held_file_id`, writes one `FILE_CONTENTS` edge from that `tap_file` to the `sbom_document`, whose `sha256` equals the file's `sha256` and the document's `content_digest`. | `tests/test_sbom_held_file.py` |
| req-computing-core-file-format-record-4 | Invalid Is Kept | Implemented | A verified document that fails to parse, recorded with `record_parse_failure` and its held file, lands as an `sbom_document` whose `parse_status` is `invalid` and whose `parse_note` names the failed check, joined to the file. | Holding the bytes is the caller's. |
| req-computing-core-file-format-record-5 | Signed And Malformed Keeps Both Facts | Implemented | A document whose signature verified and which then failed to parse has `verified` true with its signer, and `parse_status` `invalid` with a note; a source-authenticated one keeps its `authenticated_source`. | |
| req-computing-core-file-format-record-6 | Parse Outcome Is Strict | Implemented | `parse_status` accepts `valid`, `invalid` or null; `invalid` without a `parse_note`, or with one that is only whitespace, is refused, a note with any other status is refused, and a refused or not-observable document is refused any status but null. | |
| req-computing-core-file-format-record-8 | No Store, No Edge | Implemented | With the file store not enabled, importing a parsed SBOM writes the `sbom_document` with `parse_status` `valid` and no `tap_file` or `FILE_CONTENTS`; the library emits no edge without a `held_file_id`; the manifest declares no `[file_store]` table. | Ruled 2026-11-19. |
| req-computing-core-file-format-record-9 | Invalid Is Never Current | Implemented | `SbomDocument.current()` never returns a document whose `parse_status` is `invalid`, even a verified one of the highest `revision`; a lower verified revision with `parse_status` `valid` or null is current instead, and a lineage whose only verified documents are invalid has no current one. A `valid` and a null (not checked) document are equally eligible. | `tests/test_sbom_held_file.py::TestInvalidIsNeverCurrent`. Ruled 2026-11-28 (file-system Q21). |

### Host File Held As
----
RID: `req-computing-core-file-held-as`

Status: `Implemented`

`computing_core__file` stays what it was: a file observed on a host, with no content facts. When TAP
holds a copy of such a file in its file store, `HELD_AS__computing_core` joins the observed file to
the `tap_file` that holds the copy (ruled 2026-11-17). Core cannot name this plugin's type, so the
edge is declared here. It has plain identity and no properties. There is at most one per file: the
grid cannot yet refuse a second (tap#1237), so the writer keeps to one. It is written only when a copy
is held, so an instance with no file store never has one.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-file-held-as-1 | From A Host File To A Tap File | Implemented | `HELD_AS__computing_core` joins a `computing_core__file` to a `tap_file`; from any other source, or to any other target, it is refused. | `tests/test_sbom_held_file.py::TestHeldAs` |
| req-computing-core-file-identity-1 | [File Identity](#file-identity) | Implemented | A file is keyed by `(contained_in, file_path)`: the same path in two containers is two files. | 
| req-computing-core-file-identity-2 | [File Identity](#file-identity) | Implemented | `contained_in` is required and is the canonical reference of a keyable node; a blank or non-reference value is refused, never keyed empty. | 
| req-computing-core-file-identity-3 | [File Identity](#file-identity) | Implemented | `CONTAINS_FILE__computing_core` places a file in its container for navigation only; it is not identity, and it ends only at a `computing_core__file`. | 
| req-computing-core-file-identity-4 | [File Identity](#file-identity) | Proposed | The breaking migration refuses a database that holds file rows, before any schema change, and says to reload. | 

### File Identity

A `computing_core__file` is keyed by the node that holds its path and by the path itself, `NATURAL_KEY = (contained_in, file_path)`. Before this, a file had no identity, so a producer could not say "this file, in this container", and `/usr/bin/x` in two containers was one ambiguous node. `contained_in` is the canonical reference of the node the path is in: a host, a pod, a program, an image, any node whose type declares a natural key. Producers name whatever container they know. The convention is documented here; the grid does not bound the types.

A file with no known container is refused, not keyed empty. An empty value would silently merge unrelated same-path files, which is the silent default the house rules forbid (Q468, ruling (ii)).

`CONTAINS_FILE__computing_core` runs from the container to the file. It is navigation only, not identity: the file's key does not read edges, so the edge can never tell two files apart.

This is a breaking change for `computing_core` (a minor bump before 1.0). Migration `0011_file_container_key` refuses a database that holds file rows, the same precedent as the program migration `0002`, and says to reload. Nothing in the field migrates: TAP 0.10 is fresh-grid only (ruled 2026-11-13, Q468).

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-file-identity-1 | The Key Is The Container And The Path | Implemented | `NATURAL_KEY` is `(contained_in, file_path)`; the same path in two containers is two files, and the same container and path is one. | `tests/test_file_identity.py::TestFileIdentity` |
| req-computing-core-file-identity-2 | A Container Is Required | Implemented | `contained_in` is required; a blank value, a missing field or a value that is not a canonical reference is refused and nothing is stored. | `tests/test_file_identity.py::TestFileIdentity::test_a_file_with_no_known_container_is_refused` |
| req-computing-core-file-identity-3 | Containment Is Navigation | Implemented | `CONTAINS_FILE__computing_core` places a file in its container and does not change the file's key. | `tests/test_file_identity.py::TestFileIdentity::test_a_container_edge_places_the_file_without_being_its_identity` |
| req-computing-core-file-identity-4 | Stored Files Refuse The Migration | Proposed | Migration `0011` refuses a database holding file rows before any schema change, and its message names the reload path and the 0.10 fresh-grid rule. | Not yet tested: the plugin migration check covers the schema, not the refusal. |

### Protocol Scope
----
RID: `req-computing-core-protocols`

Status: `Proposed`

v0 stops just above layer four and does not yet commit to concrete application protocols.

#### Implementation

The plugin includes a generic `application_protocol` model as the jump-off point for later work, but it does not yet define dedicated models for HTTP, HTTPS/TLS, DNS, SSH, or similar protocols.

This keeps the plugin usable for connection and dependency modeling without forcing premature protocol taxonomy decisions.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-protocols-1 | Generic Protocol Model | Proposed | The plugin includes a generic `application_protocol` model. | |
| req-computing-core-protocols-2 | Concrete Protocols Deferred | Proposed | Specific protocols are deferred from v0. | |

### Edge Types
----
RID: `req-computing-core-edges`

Status: `Proposed`

The plugin favors a small but expressive edge family over generic catch-all edges.

#### Implementation

> **Candidate set pruned (pre-eviction, 2026-07-08).** These are aspirational candidate
> edge types, not a built inventory. Seven scaffolded-but-never-emitted edge definitions
> (`HOSTS`, `RUNS_ON`, `HAS_IP`, `AVAILABLE_AT`, `LISTENS_ON`, `CONNECTS_TO`, `PAIRED_WITH`)
> were deleted rather than frozen into the release tag as speculative surface. The only
> edges computing_core actually ships today are the ones consumers emit / seed:
> `GENERATES_FILE` (and, until 2026-10-02, `FETCHES_DOCUMENT` and `HOSTS_DOCUMENT`; see below),
> and since 2026-10-08 `DEFINES_OS_USER`, `DEFINES_OS_GROUP` and `MEMBER_OF_GROUP`
> ([OS Accounts And Groups](#os-accounts-and-groups)), and since 2026-10-14 `INSTALLS_PACKAGE`,
> `SHIPS_LIBRARY`, `LOADS_LIBRARY`, `RUNS_OPERATING_SYSTEM`, `CARRIES_CRYPTO_PROVIDER` and (since 2026-10-15) `DERIVES_FROM_SOURCE_PACKAGE`
> ([Software Inventory Edges](#software-inventory-edges)), and since 2026-10-19 `RUNS_PROGRAM` and `RUNS_IMAGE`
> ([Runtime Edges](#runtime-edges)) and `APPLICATION_FLOW_SOURCE` and `APPLICATION_FLOW_DESTINATION`
> ([Application Flow](#application-flow-modeling)).
> The candidates below return — correctly named per the add-edge skill — when a collector
> actually emits them.
>
> **Renamed 2026-09-10 (computing-core#4).** `HOSTED_BY` (document -> host) is now
> `HOSTS_DOCUMENT` (host -> document — the host is the actor, so the direction flipped) and the
> bare verb `FETCHES` is now `FETCHES_DOCUMENT`; both failed core's edge-naming check
> (`req-tap-plugin-edge-naming`: trailing preposition, bare verb) and were renamed rather than
> baselined. Migration `0003_retire_renamed_edge_types` deletes rows of the retired types on an
> upgraded grid; the next collection / seed re-emits them under the new names. Consumers
> (samsite's KEV seed + collector) move in their own follow-on.
>
> **Retired 2026-10-02 (computing-core#25; George, highbar Q133).** `FETCHES_DOCUMENT` and
> `HOSTS_DOCUMENT` are deleted, not renamed. An HTTP interaction will be modelled as a VERB NODE
> (get, put, patch, ...) with its own edges, originator -> verb node -> destination, rather than
> as one edge from the fetcher to the document; `HOSTS_DOCUMENT` (`web_host -> web_document`)
> goes with it. Migration `0005_retire_document_edge_types` deletes rows of both types on an
> upgraded grid; the `web_host` and `web_document` nodes stay. This is a breaking change for
> samsite, which seeds `HOSTS_DOCUMENT`, emits `FETCHES_DOCUMENT` from its compliance collector
> and draws `HOSTS_DOCUMENT` in its landing projection; it pins `<0.5` and moves in its own
> follow-on.
>
> `AVAILABLE_AT` was rebuilt on 2026-11-24 as `AVAILABLE_AT_IP_ADDRESS` (the edge-naming rule requires the object noun), when a source emits it (`req-computing-core-ports-6`), as was the structural `HAS_IP` shape under its current name `USES_IP_ADDRESS` (`req-computing-core-interface-4`).

Representative relationship categories for v0 include:

| Category | Candidate Edge Types | Description |
| --- | --- | --- |
| Structural | `HOSTS`, `RUNS_ON`, `CONTAINS`, `MOUNTS`, `BACKS`, `ATTACHED_TO` | Containment, hosting, and attachment relationships |
| Runtime | `RUNS_PROGRAM` and `RUNS_IMAGE` (built 2026-10-19), `SPAWNS`, `LISTENS_ON`, `CONNECTS_TO` | Runtime execution and endpoint/session relationships |
| Networking | `HAS_IP`, `AVAILABLE_AT`, `BELONGS_TO_SUBNET`, `ROUTES_VIA` | Interface and address relationships, including scanner-visible observations |
| Protocol | `USES_PROTOCOL`, `RELIES_ON_CONNECTION` | Protocol attachment and dependency |

Web-native relationships have no edge type today: the retired `HOSTS_DOCUMENT` /
`FETCHES_DOCUMENT` pair is replaced, when it is built, by HTTP verb nodes (see the retirement
note above).

The exact edge set should remain expressive and specific enough that graph queries read naturally. Reuse matters, but v0 should lean toward semantic clarity rather than collapsing too much behavior into generic edges.

The initial networking shape should support both structural and scanner-visible views:

- `program -LISTENS_ON-> port`
- `port -ATTACHED_TO-> network_interface`
- `port -AVAILABLE_AT-> ip_address`
- `network_interface -HAS_IP-> ip_address`

This allows TAP to represent:

- a richer host-centric view when interfaces are known
- a thinner externally observed view when only IP, port, and program information are available

`AVAILABLE_AT` should not require `ATTACHED_TO` to exist. `HAS_IP` is the stronger structural claim when a concrete interface is known.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-edges-1 | Expressive Edge Family | Proposed | The plugin uses a small expressive edge family rather than relying primarily on generic reusable edges. | |
| req-computing-core-edges-2 | Session Directionality | Proposed | Edge naming and direction preserve the intended client-to-server session semantics. | |
| req-computing-core-edges-3 | Dimensioned Edges | Proposed | Every declared edge type carries meaningful `tap.computing` default dimensions. | |
| req-computing-core-edges-4 | Scanner Visible Port Shape | Proposed | The edge model supports port-to-IP observations without requiring a network interface node. | |
| req-computing-core-edges-5 | Program To Port Listening | Proposed | The model expresses that a program listens on a port independently of whether interface details are known. | |

#### Open Questions

The precise boundary between "expressive enough" and "too many unique edge types" should be revisited once the first real computing graphs are queried in practice.

Should `AVAILABLE_AT` be interpreted strictly as an observed externally reachable binding, or should it also cover local-only availability claims from host telemetry sources? v0 can start broad, but future protocol and perspective work may want a sharper distinction.

### Reference Data
----
RID: `req-computing-core-reference`

Status: `Proposed`

The plugin may seed small but useful generic reference data.

#### Implementation

The first reference-data candidate is dimension nodes for the `tap.computing` category values used by the plugin. Those nodes should describe what each category means and why it exists.

The plugin may later seed small generic vocabularies such as TCP states or protocol categories if doing so proves useful, but v0 should stay conservative and avoid creating taxonomy data without a concrete graph use case.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-reference-1 | Dimension Nodes Seeded | Proposed | The plugin seeds dimension nodes describing the chosen `tap.computing` categories. | |
| req-computing-core-reference-2 | Minimal Reference Surface | Proposed | v0 seed data stays small and justified by actual graph use. | |

### Plugin Validation
----
RID: `req-computing-core-validation`

Status: `Proposed`

The plugin should pass TAP's centralized plugin validation system and encourage deeper validation before public release.

#### Implementation

The plugin should pass:

- `structure` validation during early authoring
- future `loads` and `runs` validation before the plugin is considered ready for broader publication

This matters especially for a plugin with many concrete models, where importability alone does not prove that migrations, tables, and runtime behavior are sound.

#### Acceptance Criteria

| ACID | Title | Status | Description | Notes |
| --- | --- | :---: | --- | --- |
| req-computing-core-validation-1 | Structure Validation Required | Proposed | The plugin must pass TAP plugin structure validation. | |
| req-computing-core-validation-2 | Deeper Validation Recommended | Proposed | Authors should run future `loads` and `runs` validation before publishing the plugin widely. | |

### v0 Non-Goals
----
RID: `req-computing-core-nongoals`

Status: `Proposed`

This specification does not define:

- physical hardware modeling
- cloud-provider-native resource types
- packet-level or hop-level network modeling
- UDP or IP flow modeling
- concrete application-protocol models such as HTTP, DNS, or TLS
- generic `service` or `application` models
- cross-plugin dependency contracts

These are important future concerns, but they are intentionally outside the first Computing Core pass.

## Future Work

- Split networking and protocol concerns into dedicated plugins if the graph grows deep enough to justify that boundary.
- Add richer protocol models above `application_protocol`.
- Add `udp_flow` if real use cases justify it.
- Explore packet-hop or path modeling when TAP has a stable need to reason about concrete network hops.
- Define a clearer relationship between `program`, `process`, and any future `application` or `service` concepts.
