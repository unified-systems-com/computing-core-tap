# Changelog

## [0.18.1](https://github.com/unified-systems-com/computing-core-tap/compare/v0.18.0...v0.18.1) (2027-01-02)


### Bug Fixes

* require tap 0.10.0 ([f697a3a](https://github.com/unified-systems-com/computing-core-tap/commit/f697a3a254f10c8f81cf670e33c31ad925eb1c6b))
* require tap 0.10.0 ([784b5ba](https://github.com/unified-systems-com/computing-core-tap/commit/784b5bad5b7b7403f28c8c4ecbca822e9864a9c0))

## [0.18.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.17.0...v0.18.0) (2026-12-31)


### ⚠ BREAKING CHANGES

* a file is keyed by the node that holds its path and the path

### Features

* a file is keyed by the node that holds its path and the path ([77dc929](https://github.com/unified-systems-com/computing-core-tap/commit/77dc929b63543bbde7516b24f538aa60cd70daf9))


### Bug Fixes

* **grid:** drop file_path help text the baseline migration does not carry ([b721afe](https://github.com/unified-systems-com/computing-core-tap/commit/b721afe25499d9b23022b2d55d8ba67e98036ad9))
* **grid:** review round 1 on the file identity (migration guard, index, edge target, navigation only) ([aa5e3de](https://github.com/unified-systems-com/computing-core-tap/commit/aa5e3de335639b14a67bad5a07e186cc2bc4b9de))

## [0.17.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.16.4...v0.17.0) (2026-12-31)


### ⚠ BREAKING CHANGES

* requires tap 0.10; tap 0.9 and earlier are no longer supported.

### Features

* declare at_most_one_live_per_source on every edge type ([2d4eb0a](https://github.com/unified-systems-com/computing-core-tap/commit/2d4eb0a3366ee2e66ea9151687c8fbbbdce3cd01))
* index every history table by subject and history key ([74cb444](https://github.com/unified-systems-com/computing-core-tap/commit/74cb444896bbf3e1efd7d54b3bf638fc4adda24a))


### Bug Fixes

* **boot:** state install.offline in the CI record ([e7fdb3f](https://github.com/unified-systems-com/computing-core-tap/commit/e7fdb3ff7afd6b43648d4443e362d8a87d6d153e))
* run on tap 0.10 ([40b195e](https://github.com/unified-systems-com/computing-core-tap/commit/40b195e401a6ca4b3f27fa976652185778f8f7a3))


### Documentation

* a package stream names a binary or a source package ([#167](https://github.com/unified-systems-com/computing-core-tap/issues/167)) ([ecc1a6d](https://github.com/unified-systems-com/computing-core-tap/commit/ecc1a6d86173fa7e3ad21af77ec90d535d8c06e2))

## [0.16.4](https://github.com/unified-systems-com/computing-core-tap/compare/v0.16.3...v0.16.4) (2026-12-18)


### Features

* a reserved version_id for an operating system whose version is unknown ([3727769](https://github.com/unified-systems-com/computing-core-tap/commit/3727769124b316660bb5447dd26b3aa55c0dc33c))
* a reserved version_id for an operating system whose version is unknown ([92856b1](https://github.com/unified-systems-com/computing-core-tap/commit/92856b1a0f349eeb194e8121c78b7c5a99985ebd))


### Bug Fixes

* refuse the reserved OS version in either field ([637e45a](https://github.com/unified-systems-com/computing-core-tap/commit/637e45a20668e3f6ceb2ba09c2eafb65e60e7c00))

## [0.16.3](https://github.com/unified-systems-com/computing-core-tap/compare/v0.16.2...v0.16.3) (2026-12-16)


### Bug Fixes

* raise the tap floor to v0.8.0 (tap[#1760](https://github.com/unified-systems-com/computing-core-tap/issues/1760)) ([1ce8577](https://github.com/unified-systems-com/computing-core-tap/commit/1ce8577bb47fad12b48e1979a57bba7b01549808))
* raise the tap floor to v0.8.0 (tap[#1760](https://github.com/unified-systems-com/computing-core-tap/issues/1760)) ([fff256b](https://github.com/unified-systems-com/computing-core-tap/commit/fff256b8b0865a164bfe3058ad0dc64fdc883170))

## [0.16.2](https://github.com/unified-systems-com/computing-core-tap/compare/v0.16.1...v0.16.2) (2026-12-14)


### Bug Fixes

* raise the CycloneDX size cap from 8 MiB to 32 MiB ([8eaf7a8](https://github.com/unified-systems-com/computing-core-tap/commit/8eaf7a8a035e0b57358fb9cbb81e5c8c0159308e))
* raise the CycloneDX size cap from 8 MiB to 32 MiB ([6075fe7](https://github.com/unified-systems-com/computing-core-tap/commit/6075fe77045c3cf716d097602456e0cafad3b82d))

## [0.16.1](https://github.com/unified-systems-com/computing-core-tap/compare/v0.16.0...v0.16.1) (2026-12-13)


### Features

* declare INDEXES_PLATFORM_IMAGE, an image index listing a platform image ([c778168](https://github.com/unified-systems-com/computing-core-tap/commit/c778168935a7c3a3a417ace4b697774c3befac3c))
* declare INDEXES_PLATFORM_IMAGE, an image index listing a platform image ([1396a68](https://github.com/unified-systems-com/computing-core-tap/commit/1396a68d2f6becf68eb4d2d629417f25f460edf4))

## [0.16.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.15.0...v0.16.0) (2026-12-13)


### ⚠ BREAKING CHANGES

* every writer of computing_core__source_package must send distro. Today only computing_core's own SBOM parser writes it.

### Features

* key a source package by the distribution that built it ([91dd745](https://github.com/unified-systems-com/computing-core-tap/commit/91dd745dd5742ed292b5f9f9ba910db6b9e1b886))


### Bug Fixes

* a row stored as plaintext is read-only while the installation refuses plaintext ([7b25907](https://github.com/unified-systems-com/computing-core-tap/commit/7b25907dc275786869446af1e43bddc1e980c6b3))


### Documentation

* state source_package's distro rule plainly, and fix a stale criterion reference ([3f2d5cd](https://github.com/unified-systems-com/computing-core-tap/commit/3f2d5cd1d9ccc1b49dc625a157fc7372536fe3df))

## [0.15.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.14.2...v0.15.0) (2026-12-13)


### ⚠ BREAKING CHANGES

* every writer of computing_core__package must send distro (and a language package's namespaced name); a package without it is refused. Grids holding packages are reloaded. Writers to update: anchore, tenable, qualys first.

### Features

* key a package by its distribution, and a language package's name by its namespace ([f0e89fe](https://github.com/unified-systems-com/computing-core-tap/commit/f0e89fe1b833c754358b1cedb6fd8694af8be536))


### Bug Fixes

* refuse a distribution purl whose namespace has more than one segment ([94ed1b9](https://github.com/unified-systems-com/computing-core-tap/commit/94ed1b9fc47a17281202b86b945ad089b7d66069))

## [0.14.2](https://github.com/unified-systems-com/computing-core-tap/compare/v0.14.1...v0.14.2) (2026-12-11)


### Features

* SBOM parser draws rpm source packages from the source RPM ([8c3c2c8](https://github.com/unified-systems-com/computing-core-tap/commit/8c3c2c840dd5f998b778289e6fd1031cc696f788))
* SBOM parser draws rpm source packages from the source RPM ([60433df](https://github.com/unified-systems-com/computing-core-tap/commit/60433dfbd4a5e485c8ec8a1173504fbafdc739a4))

## [0.14.1](https://github.com/unified-systems-com/computing-core-tap/compare/v0.14.0...v0.14.1) (2026-12-11)


### Features

* package_stream node, the subject of a vendor's per-package statement ([9aff5d0](https://github.com/unified-systems-com/computing-core-tap/commit/9aff5d06e2e625644c850feb53adb94a869f7a5b))
* package_stream node, the subject of a vendor's per-package statement ([d213d2c](https://github.com/unified-systems-com/computing-core-tap/commit/d213d2caa7ab0065e6403c1d3370a665800c38b8))


### Bug Fixes

* keep unbounded stream key columns out of every btree index ([5bdfa10](https://github.com/unified-systems-com/computing-core-tap/commit/5bdfa10757e52dc35277c5e7fb06d6555252417e))

## [0.14.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.13.3...v0.14.0) (2026-12-11)


### ⚠ BREAKING CHANGES

* AWS_EC2, AWS_AUTOSCALING_GROUP, AWS_TAG, HOST_GROUP_TYPES, aws_tag_group_stable_id, AWS_ACCOUNT_ID_PATTERN, AWS_REGION_CODE_PATTERN, aws_autoscaling_group_stable_id, split_aws_autoscaling_group_stable_id and models.host_group.STABLE_ID_PATTERNS are removed, and computing_core no longer checks any host group's stable_id shape.

### Features

* computing_core names nothing AWS; remove the AWS host and group types ([796a5de](https://github.com/unified-systems-com/computing-core-tap/commit/796a5deac1f471a653e5ec61f78f0e54e64429f0))


### Bug Fixes

* drop the last AWS service names; import migration 0005 by literal name ([191b9b7](https://github.com/unified-systems-com/computing-core-tap/commit/191b9b760e6ce516f03f8ebc01e8a96049fff6f9))

## [0.13.3](https://github.com/unified-systems-com/computing-core-tap/compare/v0.13.2...v0.13.3) (2026-12-11)


### Bug Fixes

* key aws-autoscaling-group host groups by account:region:name ([f4ddb8e](https://github.com/unified-systems-com/computing-core-tap/commit/f4ddb8e38cad358dd47336e9cc460e3be31baf4b))
* key aws-autoscaling-group host groups by account:region:name ([34f7eb9](https://github.com/unified-systems-com/computing-core-tap/commit/34f7eb9094a5a2cd93d0dce5a48e8563e0630dd5))

## [0.13.2](https://github.com/unified-systems-com/computing-core-tap/compare/v0.13.1...v0.13.2) (2026-12-10)


### Features

* host_group node and MEMBER_OF_HOST_GROUP (SAV-1/SAV-2) ([d438fc5](https://github.com/unified-systems-com/computing-core-tap/commit/d438fc5c911fc30f040c969c340b42464de1182a))
* host_group node and MEMBER_OF_HOST_GROUP (SAV-1/SAV-2) ([5116e1e](https://github.com/unified-systems-com/computing-core-tap/commit/5116e1e0a11edace18be1cfaf378f1b83871130c))


### Bug Fixes

* hash-index host_group.stable_id and correct the Q6 citation ([623964d](https://github.com/unified-systems-com/computing-core-tap/commit/623964df8dded28c5217818463dc53375d1d14a4))

## [0.13.1](https://github.com/unified-systems-com/computing-core-tap/compare/v0.13.0...v0.13.1) (2026-12-07)


### Bug Fixes

* raise the tap floor to v0.7.1 with the boot-record identity block (tap[#1760](https://github.com/unified-systems-com/computing-core-tap/issues/1760)) ([2a6be03](https://github.com/unified-systems-com/computing-core-tap/commit/2a6be03470d5215a5d9ed84db419da4035384ce8))
* raise the tap floor to v0.7.1 with the boot-record identity block (tap[#1760](https://github.com/unified-systems-com/computing-core-tap/issues/1760)) ([8638f39](https://github.com/unified-systems-com/computing-core-tap/commit/8638f39291fd920d26b495a17e474ea0bd5ea6eb))


### Documentation

* **spec:** record the qualys-host host type ([f83fc65](https://github.com/unified-systems-com/computing-core-tap/commit/f83fc652fa4c76f591620fb915755509f54dbf76))
* **spec:** record the qualys-host host type ([5896511](https://github.com/unified-systems-com/computing-core-tap/commit/5896511232503792c420758b2d5d2db04d278dd8))

## [0.13.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.12.0...v0.13.0) (2026-11-29)


### ⚠ BREAKING CHANGES

* a program write must carry runs_on, a canonical reference of a runner whose type declares a natural key. Existing program rows have none and must be reloaded.

### Features

* a program is a running instance, keyed by what runs it ([636096f](https://github.com/unified-systems-com/computing-core-tap/commit/636096f79bd94f52ef85a7c5a9f6a67a08292708))


### Bug Fixes

* entry takes path characters only, and 0002 refuses to roll back over programs ([61d8e6e](https://github.com/unified-systems-com/computing-core-tap/commit/61d8e6e01a3a9bdd0e81aaa71fa8d4c16537005a))
* program migration fails closed, entry refuses arguments, validate extends the base hook ([2c72c66](https://github.com/unified-systems-com/computing-core-tap/commit/2c72c66da219ab9b33ab200cf5147596709dd775))

## [0.12.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.11.4...v0.12.0) (2026-11-29)


### ⚠ BREAKING CHANGES

* needs TAP >= 0.6.0; a database holding the pre-reset chain must be reloaded.

### Features

* reset to one 0001_baseline at the TAP 0.6.0 floor ([91172e1](https://github.com/unified-systems-com/computing-core-tap/commit/91172e1ab031808bc8011a07a96109eb31b56d5d))

## [0.11.4](https://github.com/unified-systems-com/computing-core-tap/compare/v0.11.3...v0.11.4) (2026-11-28)


### Features

* **computing_core:** the SBOM document is a held file's format record, with the store optional ([c967fb3](https://github.com/unified-systems-com/computing-core-tap/commit/c967fb32e65a0d8809663bfc42c749e2e32ed5bf))


### Bug Fixes

* **sbom:** a whitespace parse_note does not name a check; record_parse_failure says it is never current ([d500ebb](https://github.com/unified-systems-com/computing-core-tap/commit/d500ebbba617ecaa93eb75a8a7ce6b68bdd02a30))

## [0.11.3](https://github.com/unified-systems-com/computing-core-tap/compare/v0.11.2...v0.11.3) (2026-11-25)


### Bug Fixes

* **addresses:** an IPv4-mapped IPv6 spelling is stored and keyed as IPv4 ([533bd4b](https://github.com/unified-systems-com/computing-core-tap/commit/533bd4b7bfec72243c219d960779b3820d0a1221))
* **addresses:** an IPv4-mapped IPv6 spelling is stored and keyed as IPv4 ([9e1a5cf](https://github.com/unified-systems-com/computing-core-tap/commit/9e1a5cfa5389d751577c8aa9cd86d4508830dbb3))
* **migrations:** 0021 refuses while a stored address keeps the mapped spelling ([9030342](https://github.com/unified-systems-com/computing-core-tap/commit/903034246074ccfa20955d5d012869de11bf4043))
* ship the history event-time migration on the tap v0.5.0 floor ([db73796](https://github.com/unified-systems-com/computing-core-tap/commit/db737968c7348877c6251546216d68c269faceec))
* ship the history event-time migration on the tap v0.5.0 floor ([2ebf44a](https://github.com/unified-systems-com/computing-core-tap/commit/2ebf44a83221a3c7fbef46835fb849269f3b21c3))

## [0.11.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.11...v0.11.0) (2026-11-24)


### ⚠ BREAKING CHANGES

* **computing_core:** writers stamp host_type / kubernetes_cluster_type / tap.computing.host / tap.computing.network_name on the envelope's dimensions instead of sending realm, host_realm, host_stable_id or network_name fields.

### Features

* **computing_core:** declare tap.computing.credential and tag the key types ([c0adb59](https://github.com/unified-systems-com/computing-core-tap/commit/c0adb59da9d7220e54942b527c82e5e64ade4e25))
* **computing_core:** identity dimensions replace the realm, host-scope and network columns ([5d05465](https://github.com/unified-systems-com/computing-core-tap/commit/5d05465b2e492d3c9247ea4ddee2e9e27756275f))
* **computing_core:** make tap.computing.credential open and document mfa_device ([1381e7e](https://github.com/unified-systems-com/computing-core-tap/commit/1381e7e095acaeb844f4a9a2b71873db32f9f6fd))
* **computing_core:** name each conventional host and cluster type as a constant ([807b87e](https://github.com/unified-systems-com/computing-core-tap/commit/807b87eae9eafb99987b210dac0fc8cdaec8ccb4))
* declare event time for every model (tap v0.4.7) ([26c2785](https://github.com/unified-systems-com/computing-core-tap/commit/26c2785efd3f06f9b5f60f4a321bbf51a14683b3))
* declare event time for every model (tap v0.4.7) ([bbc6380](https://github.com/unified-systems-com/computing-core-tap/commit/bbc6380e965e77cbc88758053cd7af9fcbe1cfe5))


### Bug Fixes

* **computing_core:** a port's address is shareable and its number observed ([586abb7](https://github.com/unified-systems-com/computing-core-tap/commit/586abb71d1765dade57b3d31b3ad5579547ba91b))
* **computing_core:** host_type and kubernetes_cluster_type are open, with conventions ([b7c2ebc](https://github.com/unified-systems-com/computing-core-tap/commit/b7c2ebc28606fb491a7d2221bc2c1c017ea600fc))
* host declares no event time (owner ruling Q48a) ([39f0072](https://github.com/unified-systems-com/computing-core-tap/commit/39f00720acd134f25b86248f6eb999f7f20bbc82))

## [0.10.11](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.10...v0.10.11) (2026-11-23)


### Bug Fixes

* **models:** move save-time canonicalisation onto core's write hooks ([e79a6bc](https://github.com/unified-systems-com/computing-core-tap/commit/e79a6bcbf4f89cad7f788adaa1041eaea7eeff45))
* **models:** move save-time canonicalisation onto core's write hooks ([fb88496](https://github.com/unified-systems-com/computing-core-tap/commit/fb884960fde10bbd96af9b91900f0d106f92480f))

## [0.10.10](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.9...v0.10.10) (2026-11-22)


### Features

* **application-flow:** a flow retires with either end, as a compound edge's middle node ([#94](https://github.com/unified-systems-com/computing-core-tap/issues/94)) ([61bdc46](https://github.com/unified-systems-com/computing-core-tap/commit/61bdc46e756a070bee843ac9c76d9dcae04d7b56))

## [0.10.9](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.8...v0.10.9) (2026-11-20)


### Features

* **image-tag:** expand short Docker Hub references to canonical form ([#89](https://github.com/unified-systems-com/computing-core-tap/issues/89)) ([6ce4121](https://github.com/unified-systems-com/computing-core-tap/commit/6ce412108a89a51320fe8f515051b25bd4dfa662))

## [0.10.8](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.7...v0.10.8) (2026-11-12)


### Features

* **computing_core:** declare the tap.computing.cloud dimension ([#81](https://github.com/unified-systems-com/computing-core-tap/issues/81)) ([e52d04e](https://github.com/unified-systems-com/computing-core-tap/commit/e52d04ef36ba5a9ee05039d7a5d38953514b3356))
* **computing_core:** network and loopback_address types; ip_address refuses host-scoped addresses ([#79](https://github.com/unified-systems-com/computing-core-tap/issues/79)) ([a975736](https://github.com/unified-systems-com/computing-core-tap/commit/a97573684cc3150b70f7f1ccdb96fc42abb4967d))
* **computing_core:** seed the network_name, host and Kubernetes dimension nodes ([#80](https://github.com/unified-systems-com/computing-core-tap/issues/80)) ([0267195](https://github.com/unified-systems-com/computing-core-tap/commit/02671959252f3ec90ee4118f65141e6fa941f9b0))

## [0.10.7](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.6...v0.10.7) (2026-11-11)


### Features

* **kubernetes:** a namespace, a node and a pod keep their annotations ([18d932c](https://github.com/unified-systems-com/computing-core-tap/commit/18d932c96e74ad8e783b08ab9a34c313a634c233))
* **kubernetes:** a namespace, a node and a pod keep their annotations ([81ca92e](https://github.com/unified-systems-com/computing-core-tap/commit/81ca92e695d22c8349dc38829972a7d2b51b49d5))


### Bug Fixes

* **kubernetes:** refuse the annotation that holds a whole applied manifest ([4b5727d](https://github.com/unified-systems-com/computing-core-tap/commit/4b5727d0a996780384ff08173e83fc6a89f0e608))


### Documentation

* **kubernetes:** say which write path the annotation check covers ([7b2ef9c](https://github.com/unified-systems-com/computing-core-tap/commit/7b2ef9c5d1e9464c30969203b4801f7ec2eff517))

## [0.10.6](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.5...v0.10.6) (2026-11-11)


### Features

* **image:** generic image facts on the host, and an image tag type ([dc6a15f](https://github.com/unified-systems-com/computing-core-tap/commit/dc6a15f6c2239d783025529102f69d6400119523))
* **image:** generic image facts on the host, and an image tag type ([a13fa72](https://github.com/unified-systems-com/computing-core-tap/commit/a13fa720163fb6efea2479280c757f38f2b76600))


### Bug Fixes

* **image:** detected_at must be a date-time with a zone; a build time with no zone is refused as a datetime too ([7cc8644](https://github.com/unified-systems-com/computing-core-tap/commit/7cc864446ddb5acc7b33c5e3c83f93c0e863d4e0))


### Documentation

* **spec:** say what TAGS_IMAGE does not check ([0819908](https://github.com/unified-systems-com/computing-core-tap/commit/0819908ff58dca0b635b16aaa5420291204a5bfc))

## [0.10.5](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.4...v0.10.5) (2026-11-10)


### Features

* **sbom:** parse an unsigned document from an authenticated source, and never call it verified ([18e7987](https://github.com/unified-systems-com/computing-core-tap/commit/18e79872fb87d1bc57bd7d0deb4a1a5aff8df498))
* **sbom:** parse an unsigned document from an authenticated source, and never call it verified ([84609f8](https://github.com/unified-systems-com/computing-core-tap/commit/84609f824cbb56de177c16cf01a18f994eb6e959))


### Bug Fixes

* **sbom:** authenticated_source is in the validation schema beside signer and verification_note ([85cdc86](https://github.com/unified-systems-com/computing-core-tap/commit/85cdc864095d95a268951cc1a9036518a07e2c64))
* **sbom:** restore the Model Catalog the last commit deleted by mistake; a source is never only whitespace ([fca8292](https://github.com/unified-systems-com/computing-core-tap/commit/fca829276ca0016f2c7624602f81d6d0bf82bb24))


### Documentation

* **kubernetes:** the cluster name is the display name under any realm ([d542769](https://github.com/unified-systems-com/computing-core-tap/commit/d542769594d4ed901bd1e03a00bc2800519198f8))
* **spec:** a cluster realm for a name only one source configured ([7ab3a6b](https://github.com/unified-systems-com/computing-core-tap/commit/7ab3a6b4c8048372e86e35e023321536461fad23))
* **spec:** a cluster realm for a name only one source configured ([8e42daf](https://github.com/unified-systems-com/computing-core-tap/commit/8e42dafbf62ed161975cf398080507014a7ce726))
* **spec:** propose a source-authenticated SBOM outcome, for the maintainer to rule on ([1da8e04](https://github.com/unified-systems-com/computing-core-tap/commit/1da8e041863c20263f1743103b1b7ea2388accdd))
* **spec:** the document field table says which outcomes are parsed and how null is told apart ([e4511bb](https://github.com/unified-systems-com/computing-core-tap/commit/e4511bb0ee49e1965eb3ac53c6d1b42e69d8efe6))

## [0.10.4](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.3...v0.10.4) (2026-11-09)


### Features

* **kubernetes:** cluster, namespace, pod, node and container types with placement edges ([3ebd3b1](https://github.com/unified-systems-com/computing-core-tap/commit/3ebd3b1478de6c9c7f02033e180e0c739ef8e3c3))
* **kubernetes:** cluster, namespace, pod, node and container types with placement edges ([f9f0ae1](https://github.com/unified-systems-com/computing-core-tap/commit/f9f0ae12024bc8559c93a4c3e490dca8fe7b26f2))


### Bug Fixes

* **kubernetes:** nothing is contained by the cluster ([d4abd4e](https://github.com/unified-systems-com/computing-core-tap/commit/d4abd4e0e0c4ae62ce5c6c0378c6093796527c4d))
* **kubernetes:** say which types constrain inbound edges; test the uid-alone cost ([df3cc11](https://github.com/unified-systems-com/computing-core-tap/commit/df3cc1167a8941904493d5a9b8bdc15c29a0bbac))

## [0.10.3](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.2...v0.10.3) (2026-11-03)


### Features

* **computing_core:** oci-digest realm for image hosts ([e14131b](https://github.com/unified-systems-com/computing-core-tap/commit/e14131be5e76135891c6ebcdc166674ccc2cde39))
* **computing_core:** oci-digest realm for image hosts ([ef04119](https://github.com/unified-systems-com/computing-core-tap/commit/ef04119f98bb14e25186055255f42c93d3ee0d13))
* **computing_core:** the module type and LOADS_MODULE, CONTAINS_MODULE, IMPORTS_MODULE ([a1f597b](https://github.com/unified-systems-com/computing-core-tap/commit/a1f597b4a7da96da8d7447651544b3402454ed80))
* **computing_core:** the module type and LOADS_MODULE, CONTAINS_MODULE, IMPORTS_MODULE ([6825a1d](https://github.com/unified-systems-com/computing-core-tap/commit/6825a1d78923371d16ca54c38b6e5d7e2d205408))


### Bug Fixes

* **manifest:** write plugin_version without the v prefix ([87b6d55](https://github.com/unified-systems-com/computing-core-tap/commit/87b6d55783c6bd334bf1ce657347e373a1fc0599))
* **manifest:** write plugin_version without the v prefix ([d345f10](https://github.com/unified-systems-com/computing-core-tap/commit/d345f108b1b3ebaecf6ff03e3d395dda3a9b8b97))
* **sbom-document:** accept any edge whose definition permits it, instead of none ([8c5dc18](https://github.com/unified-systems-com/computing-core-tap/commit/8c5dc180964b040d8ab3489fe8367909c1feb271))
* **sbom-document:** accept any edge whose definition permits it, instead of none ([ca60ed9](https://github.com/unified-systems-com/computing-core-tap/commit/ca60ed9bf65636d2b61eb0e518c45d901239f3cc))


### Documentation

* **spec:** the module type with a language, and its three edges ([443db91](https://github.com/unified-systems-com/computing-core-tap/commit/443db91decde614c79e75a5cc8bf7fe8381db4ce))

## [0.10.2](https://github.com/unified-systems-com/computing-core-tap/compare/v0.10.1...v0.10.2) (2026-10-21)


### Features

* **computing_core:** RUNS_PACKAGE, USES_KEY and an operating system running a program ([0df4b62](https://github.com/unified-systems-com/computing-core-tap/commit/0df4b62f3da6b6cdb2fc41cd972fc772f250556d))
* **computing_core:** RUNS_PACKAGE, USES_KEY and an operating system running a program ([e59881e](https://github.com/unified-systems-com/computing-core-tap/commit/e59881e0dd5c540d99495e84287c2949d8a9b64d))


### Bug Fixes

* **release:** set the release-please manifest to the released version, 0.10.1 ([45aad44](https://github.com/unified-systems-com/computing-core-tap/commit/45aad4428feb9f806888832a767a5fce2f9f0acf))
* **release:** set the release-please manifest to the released version, 0.10.1 ([90e2d1e](https://github.com/unified-systems-com/computing-core-tap/commit/90e2d1e53df8f27f9337d4f35e2677e5a9317895))

## [0.5.0](https://github.com/unified-systems-com/computing-core-tap/compare/v0.4.0...v0.5.0) (2026-10-08)


### ⚠ BREAKING CHANGES

* computing_core__user no longer exists. samsite seeds it and pins <0.5. It moves to identity_core__human in unified-systems-com/samsite-tap#33.
* FETCHES_DOCUMENT__computing_core and HOSTS_DOCUMENT__computing_core no longer exist. samsite seeds HOSTS_DOCUMENT, emits FETCHES_DOCUMENT and draws HOSTS_DOCUMENT in its landing projection; it pins <0.5 and must move before taking 0.5.

### Features

* host, os_user and os_group; retire computing_core__user ([958aaee](https://github.com/unified-systems-com/computing-core-tap/commit/958aaee7ec26cb1ff3b207d607b78058b0cdf49e))
* retire FETCHES_DOCUMENT and HOSTS_DOCUMENT [via highbar] ([71be3ec](https://github.com/unified-systems-com/computing-core-tap/commit/71be3ec2b7653b52299dfad8d45a5f1abd741739))


### Bug Fixes

* **boot:** pin the commit beside every git source's rev in the CI record ([f0ce777](https://github.com/unified-systems-com/computing-core-tap/commit/f0ce777f8171b185c469b48508ebb28beee2716b))
* **boot:** pin the commit beside every git source's rev in the CI record [via bom-bom] ([7ded2ba](https://github.com/unified-systems-com/computing-core-tap/commit/7ded2bace4a59f64deeffd570ae79259c67b4430))
* **manifest:** raise the tap floor to 0.3.0 ([9c61074](https://github.com/unified-systems-com/computing-core-tap/commit/9c61074a08912bfa7d8cb657424a5c8ac8fc39d8))


### Documentation

* cite issues, not session rulings, in code and spec ([2b52adc](https://github.com/unified-systems-com/computing-core-tap/commit/2b52adce02fa296a64198f0440dcbd4d8846a24e))
* **models:** say plainly that a POSIX rename is a new os_user / os_group ([8ec1aa4](https://github.com/unified-systems-com/computing-core-tap/commit/8ec1aa48738dc9c13c893ee999c4ae1cc0e6cc0b))
