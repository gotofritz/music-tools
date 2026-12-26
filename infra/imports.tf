# What the repository already had on GitHub, adopted into Terraform's state by
# the first apply. After that, these blocks do nothing and can go.

import {
  to = module.music-tools.github_repository.this
  id = "music-tools"
}

import {
  to = module.music-tools.github_branch_default.this
  id = "music-tools"
}

import {
  to = module.music-tools.github_repository_ruleset.default_branch
  id = "music-tools:20917129"
}
