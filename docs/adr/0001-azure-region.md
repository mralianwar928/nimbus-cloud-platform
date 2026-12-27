# ADR 0001: Deploy all Azure resources to Sweden Central

- Status: Accepted
- Date: 2026-12-27

## Context
The Azure for Students subscription has a policy that only allows five regions:
swedencentral, austriaeast, germanywestcentral, belgiumcentral and norwayeast.
Germany West Central would be closest to the main users, but creating
PostgreSQL Flexible Servers there is restricted for this subscription type
("Provisioning is restricted in this region"). Norway East has the same restriction.

## Decision
Deploy all Nimbus resources (Container Apps, PostgreSQL, Key Vault, Storage,
Log Analytics) to a single region: Sweden Central.

## Reasons
- The database can be created there, including the free Burstable B1MS tier.
- Keeping the API and the database in one region keeps latency low (about 1 ms
  per database call instead of about 25 to 30 ms across regions).
- Traffic between Azure regions is billed; traffic inside one region is not.
- Sweden Central is an established EU region with all required services;
  Austria East and Belgium Central are newer and were not chosen for that reason.

## Consequences
- Data stays in the EU.
- If Microsoft lifts the restriction in Germany West Central, moving is possible
  by changing one Terraform variable and redeploying.
