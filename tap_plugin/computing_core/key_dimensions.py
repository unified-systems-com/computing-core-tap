"""The identity-bearing dimensions computing_core's natural keys name (form 3, unified-systems-com/tap#1355).

A key entry that names a dimension (``tap_grid.natural_key.dimension_entry``) is read from the
writer's envelope dimensions, never from the payload, and is fixed on the row once written. Each
dimension here is declared in ``grift/dimension.grift.json`` with ``usable_in_keys: true``; core
refuses a key that names one without it (``req-grid-dimension-knobs-3``).

Before form 3, plain string columns stood in for these dimensions: a second vocabulary that was
declared nowhere. This module derives no ids; it only names the dimensions.

Spec: specs/spec-computing-core-v0.md (req-computing-core-dimensions, req-computing-core-host).
"""

from typing import Final

from tap_grid.natural_key import dimension_entry

#: Whose numbering a host's ``stable_id`` comes from (req-computing-core-host).
HOST_TYPE: Final[str] = "tap.computing.host_type"
#: Whose numbering a host group's ``stable_id`` comes from (req-computing-core-host-group).
HOST_GROUP_TYPE: Final[str] = "tap.computing.host_group_type"
#: Whose numbering a cluster's ``stable_id`` comes from (req-computing-core-kubernetes).
KUBERNETES_CLUSTER_TYPE: Final[str] = "tap.computing.kubernetes_cluster_type"
#: The host a host-scoped thing belongs to, valued by the host's spine natural key (req-computing-core-dimensions-6).
HOST: Final[str] = "tap.computing.host"
#: The address space an address belongs to (req-computing-core-dimensions).
NETWORK_NAME: Final[str] = "tap.computing.network_name"

HOST_TYPE_ENTRY: Final[str] = dimension_entry(HOST_TYPE)
HOST_GROUP_TYPE_ENTRY: Final[str] = dimension_entry(HOST_GROUP_TYPE)
KUBERNETES_CLUSTER_TYPE_ENTRY: Final[str] = dimension_entry(KUBERNETES_CLUSTER_TYPE)
HOST_ENTRY: Final[str] = dimension_entry(HOST)
NETWORK_NAME_ENTRY: Final[str] = dimension_entry(NETWORK_NAME)

#: The host types in use: TAP conventions for ``tap.computing.host_type``, which is OPEN (George
#: 2026-11-24, dimensional-reload Q4c: "tap conventions with open lists is the way"). A producer whose
#: authority is not listed uses a new value and documents it in the spec's "Host types in use" table;
#: these constants exist so the plugins that share a convention spell it identically. A cloud provider's
#: own instance numbering is named by that provider's plugin, never here: computing_core stays
#: vendor-agnostic (George 2026-12-10, Q25).
#: Each conventional host type by name, so a writer imports the spelling instead of retyping it.
GITHUB_RUNNER: Final[str] = "github-runner"
MACHINE_ID: Final[str] = "machine-id"
ASSERT: Final[str] = "assert"
OCI_DIGEST: Final[str] = "oci-digest"
KUBERNETES_NODE_UID: Final[str] = "kubernetes-node-uid"
HOST_TYPES: Final[tuple[str, ...]] = (GITHUB_RUNNER, MACHINE_ID, ASSERT, OCI_DIGEST, KUBERNETES_NODE_UID)
#: The cluster types in use: conventions for ``tap.computing.kubernetes_cluster_type``, which is open.
KUBE_SYSTEM_UID: Final[str] = "kube-system-uid"
ANCHORE_INVENTORY: Final[str] = "anchore-inventory"
KUBERNETES_CLUSTER_TYPES: Final[tuple[str, ...]] = (KUBE_SYSTEM_UID, ASSERT, ANCHORE_INVENTORY)
#: ``tap.computing.host_group_type`` is open and computing_core names no group type: a group type is
#: named, and its ``stable_id`` shape documented and checked, by the plugin that writes it, in its own
#: spec (req-computing-core-host-group-2, George 2026-12-10, Q25).
