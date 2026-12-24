### Fixed

- **The first look at a repo names the database behind an ORM.** It reads the Prisma schema, the Drizzle config and compose files, so an app on Prisma and PostgreSQL no longer shows only Prisma.
- **It no longer says "0 things to deploy" about an app that has no file for deploying.** It counts the site and the workers that `package.json` starts, and says that's where the count comes from. A `Procfile` or `render.yaml` counts each process it lists, and a worker beside a site on Vercel or Netlify counts too.
