"""The identity-bearing dimensions computing_core's natural keys name (form 3, unified-systems-com/tap#1355).

A key entry that names a dimension (``tap_grid.natural_key.dimension_entry``) is read from the
writer's envelope dimensions, never from the payload, and is fixed on the row once written. Each
dimension here is declared in ``grift/dimension.grift.json`` with ``usable_in_keys: true``; core
refuses a key that names one without it (``req-grid-dimension-knobs-3``).

Before form 3, plain string columns stood in for these dimensions: a second vocabulary that was
declared nowhere. This module derives no ids; it only names the dimensions.

Spec: specs/spec-computing-core-v0.md (req-computing-core-dimensions, req-computing-core-host).
"""

import re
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
#: these constants exist so the plugins that share a convention spell it identically.
#: Each conventional host type by name, so a writer imports the spelling instead of retyping it.
AWS_EC2: Final[str] = "aws-ec2"
GITHUB_RUNNER: Final[str] = "github-runner"
MACHINE_ID: Final[str] = "machine-id"
ASSERT: Final[str] = "assert"
OCI_DIGEST: Final[str] = "oci-digest"
KUBERNETES_NODE_UID: Final[str] = "kubernetes-node-uid"
HOST_TYPES: Final[tuple[str, ...]] = (AWS_EC2, GITHUB_RUNNER, MACHINE_ID, ASSERT, OCI_DIGEST, KUBERNETES_NODE_UID)
#: The cluster types in use: conventions for ``tap.computing.kubernetes_cluster_type``, which is open.
KUBE_SYSTEM_UID: Final[str] = "kube-system-uid"
ANCHORE_INVENTORY: Final[str] = "anchore-inventory"
KUBERNETES_CLUSTER_TYPES: Final[tuple[str, ...]] = (KUBE_SYSTEM_UID, ASSERT, ANCHORE_INVENTORY)
#: The host group types in use: conventions for ``tap.computing.host_group_type``, which is OPEN. Two are
#: documented: an AWS Auto Scaling group, and a group an AWS tag declares. Other group types are documented
#: here and in the spec's "Host group types in use" table as they are ruled (stackarmor_vdr critical path,
#: George 2026-12-10: Q6b, Q12 and Q15).
#: An AWS Auto Scaling group, keyed ``<account>:<region>:<name>`` (``aws_autoscaling_group_stable_id``). George
#: chose option b of atc2 Q20 ("re-key ASG groups by ``<account>:<region>:<name>`` so the tag and a collected ASG
#: are one group", atc2's option text), 2026-12-10; aws-core-tap#347.
AWS_AUTOSCALING_GROUP: Final[str] = "aws-autoscaling-group"
#: A group declared by one AWS tag ``Key=Value``: ONE group across every AWS account, so the key never names
#: an account (George 2026-12-10, Q15: "Q15 recommendation 1, across accounts").
AWS_TAG: Final[str] = "aws-tag"
HOST_GROUP_TYPES: Final[tuple[str, ...]] = (AWS_AUTOSCALING_GROUP, AWS_TAG)


def aws_tag_group_stable_id(key: str, value: str) -> str:
    """The ``stable_id`` of the ``aws-tag`` host group that tag ``key``/``value`` declares.

    ``<Key>=<Value>``, with ``%`` written ``%25`` and ``=`` written ``%3D`` in the KEY only (``%`` first,
    so an encoded key never reads back as another). An AWS tag key may itself contain ``=``; once the
    key is encoded, the first literal ``=`` is the separator, so the id is unambiguous. The value is
    kept as written. ``aws_tag_group_stable_id("team=a", "web")`` is ``"team%3Da=web"``. The group's
    ``name`` is ``<Key>=<Value>`` as written, unencoded, for display (req-computing-core-host-group-3).
    """
    if not key:
        raise ValueError("an AWS tag key is never empty")
    return f"{key.replace('%', '%25').replace('=', '%3D')}={value}"


#: An AWS account id as an ``aws-autoscaling-group`` id spells it: twelve digits.
AWS_ACCOUNT_ID_PATTERN: Final[str] = r"[0-9]{12}"
#: An AWS region code as an ``aws-autoscaling-group`` id spells it (``us-east-1``, ``us-gov-west-1``): it holds no
#: ``:``, so the id's first two ``:`` are its separators.
AWS_REGION_CODE_PATTERN: Final[str] = r"[a-z0-9-]+"


def aws_autoscaling_group_stable_id(account: str, region: str, name: str) -> str:
    """The ``stable_id`` of the ``aws-autoscaling-group`` host group for Auto Scaling group ``name``.

    ``<account>:<region>:<name>``: the 12-digit account id, the region code and the group's name as written. AWS
    makes a group name unique within one account and region, so the id names one group, and every source that
    knows those three (the group's own ARN, or an instance's ``aws:autoscaling:groupName`` tag read with the
    instance's account and region) builds the same id (req-computing-core-host-group-3). The account is digits and
    the region code holds no ``:``, so the id splits on its first two ``:`` and a name holding ``:`` is kept whole
    (``split_aws_autoscaling_group_stable_id``). A value that would not read back is refused, never guessed.
    """
    if not re.fullmatch(AWS_ACCOUNT_ID_PATTERN, account):
        raise ValueError(f"an AWS account id is twelve digits, not {account!r}")
    if not re.fullmatch(AWS_REGION_CODE_PATTERN, region):
        raise ValueError(f"an AWS region code is lowercase letters, digits and '-', not {region!r}")
    if not name:
        raise ValueError("an Auto Scaling group name is never empty")
    return f"{account}:{region}:{name}"


def split_aws_autoscaling_group_stable_id(stable_id: str) -> tuple[str, str, str]:
    """``(account, region, name)`` from an ``aws-autoscaling-group`` id, split on its first two ``:`` only.

    The inverse of ``aws_autoscaling_group_stable_id``; an id that function would not build is refused.
    """
    parts = stable_id.split(":", 2)
    if len(parts) != 3:
        raise ValueError(f"an aws-autoscaling-group id is <account>:<region>:<name>, not {stable_id!r}")
    account, region, name = parts
    aws_autoscaling_group_stable_id(account, region, name)  # refuses a part the builder would not take
    return account, region, name
