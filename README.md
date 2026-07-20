# PSC 6125: Climate Modeling and Simulation

This repository contains the source files for the **PSC 6125: Climate Modeling and Simulation** course website at **Utah State University**. The website is developed using **MkDocs** with the **Material for MkDocs** theme.

## Official Course Website

https://climate.usu.edu/people/yoshi/teaching/psc6125/

## Local Preview

Activate the MkDocs environment and start the local development server:

```bash
conda activate mkdocs
mkdocs serve
```

Then open your browser to:

```
http://127.0.0.1:8000/
```

## Build the Website

Generate the static website:

```bash
mkdocs build --clean --strict
```

The generated website is written to the `site/` directory.

## Repository Structure

```
docs/               Source Markdown files
docs/assets/        Images, animations, and videos
docs/codes/         Example source codes
docs/data/          Sample datasets
mkdocs.yml          MkDocs configuration
```

## Deployment

The generated website in the `site/` directory is deployed to the Utah Climate Center web server.

