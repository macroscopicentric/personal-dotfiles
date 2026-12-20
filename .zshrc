#
# Secrets and Local-Only Management
#

[[ -f ~/.zshrc.local ]] && source ~/.zshrc.local

#
# Aliases
#

alias ltree="ls -R | grep ":$" | sed -e 's/:$//' -e 's/[^-][^\/]*\//--/g' -e 's/^/ /' -e 's/-/|/'"

# Claude accounts: c = personal, ca = work (aligned)
alias c="CLAUDE_CONFIG_DIR=~/.claude-personal claude"
alias ca="CLAUDE_CONFIG_DIR=~/.claude-aligned claude"

# Copies hand-written Claude config into personal-dotfiles, which is a backup pushed to
# public GitHub. Live config stays in ~/.claude and ~/.claude-personal.
# No --delete: the backup's .claude/skills combines both config dirs, so mirroring either
# one would wipe the other's skills. Remove retired files from the backup by hand.
claude-backup() {
  setopt local_options err_return
  local repo=~/coding/personal-dotfiles
  rsync -a ~/.claude/base.md "$repo/.claude/"
  rsync -a ~/.claude/commands/ "$repo/.claude/commands/"
  # herdr installs and overwrites its own hook, so it isn't ours to back up.
  rsync -a --exclude herdr-agent-state.sh --exclude __pycache__ --exclude .pytest_cache \
    ~/.claude/hooks/ "$repo/.claude/hooks/"
  rsync -a ~/.claude/skills/ "$repo/.claude/skills/"
  # The personal profile's symlinked skills point back into ~/.claude/skills, copied above.
  # synced/ holds skills synced from claude.ai, not written here.
  rsync -a --no-links --exclude synced --exclude .trash \
    ~/.claude-personal/skills/ "$repo/.claude/skills/"
  rsync -a ~/.claude-personal/output-styles/ "$repo/.claude/output-styles/"
  rsync -a ~/.claude-personal/CLAUDE.md ~/.claude-personal/settings.json "$repo/.claude-personal/"
  git -C "$repo" status --short
}

alias gst="git status"
alias gd="git diff"

alias dup="docker compose up -d"
alias ddown="docker compose down"
alias dprune="docker system prune --all --force"

alias work="cd ~/coding/aligned"

# _find_sp_all_in_one, docker-sp, docker-sp-local, sp-fe-dev, sp-fe-local
# are defined in .zshenv so they work in non-interactive shells too.

alias db-sp-local="psql service=sp-local"
alias db-sp-dev="psql service=sp-dev"
alias db-sp-stg="psql service=sp-stg"

#
# Homebrew (ARM-native, /opt/homebrew takes precedence over x86 /usr/local)
#
eval "$(/opt/homebrew/bin/brew shellenv)"

#
# Fancy Brew-Installed Stuff
#

# check for zsh-completions
if type brew &>/dev/null; then
    FPATH=$(brew --prefix)/share/zsh-completions:$FPATH
fi

# check for eza (installed via brew), gives fancier ls output
if command -v eza &>/dev/null; then
    alias ll="eza --long --all"
else
    alias ll="ls -al"
fi

# check for bat (installed via brew), use that to syntax-highlight man pages
if command -v bat &>/dev/null; then
    export BAT_THEME="ansi"
    alias cat='bat'
    export MANPAGER="sh -c 'col -bx | bat -l man -p'"
fi

#
# Extra work to load git autocomplete for zsh (from https://www.oliverspryn.com/blog/adding-git-completion-to-zsh)
# This should also load poetry autocomplete for zsh if poetry is installed
# (see note in .zshenv for doc link, I modified the path on install from
# .zfunc to .zsh to match this pre-existing dir).
#
zstyle ':completion:*:*:git:*' script ~/.zsh/git-completion.bash
fpath=(~/.zsh $fpath)

autoload -Uz compinit && compinit


#
# Language-Specific Stuff
#

# bitbucket
# usage: git diff | bbsnippet "snippet title" "filename"
export BITBUCKET_WORKSPACE="waterworks"
export BITBUCKET_EMAIL="rachel@aligned.team"
bbsnippet() {
  local title="${1:-Untitled}"
  local filename="${2:-snippet.txt}"
  curl -s -X POST \
    -u "${BITBUCKET_EMAIL}:${BITBUCKET_API_TOKEN}" \
    -F "title=${title}" \
    -F "file=@-;filename=${filename}" \
    -F "is_private=true" \
    "https://api.bitbucket.org/2.0/snippets/${BITBUCKET_WORKSPACE}" \
  | jq -r '.links.html.href'
}

# nvm
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"  # This loads nvm
[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"  # This loads nvm bash_completion

# mise (overrides nvm for projects with .tool-versions)
eval "$(mise activate zsh)"

# python
eval "$(pyenv init -)"
eval "$(pyenv virtualenv-init -)"

# ruby
alias be="bundle exec"
if which rbenv > /dev/null; then eval "$(rbenv init - zsh)"; fi

# java
# mvn doesn't play nicely with the claude code sandbox egress proxy (java ignores
# HTTPS_PROXY).
mvn() {
  if [[ $HTTPS_PROXY != http://*:*@127.0.0.1:* ]]; then
    command mvn "$@"
    return
  fi
  local p=${HTTPS_PROXY#http://}
  local creds=${p%@*} hp=${p##*@}
  local settings
  settings=$(mktemp "${TMPDIR:-/tmp}/mvn-sandbox-settings.XXXXXX") || return
  chmod 600 "$settings"
  cat > "$settings" <<EOF
<settings>
  <proxies>
    <proxy>
      <id>claude-sandbox</id>
      <active>true</active>
      <protocol>https</protocol>
      <host>${hp%:*}</host>
      <port>${hp##*:}</port>
      <username>${creds%%:*}</username>
      <password>${creds#*:}</password>
      <nonProxyHosts>localhost|127.0.0.1</nonProxyHosts>
    </proxy>
  </proxies>
</settings>
EOF
  command mvn -gs "$settings" "$@"
  local rc=$?
  rm -f "$settings"
  return $rc
}


#
# Prompt Shenanigans
# Most basic info pulled from https://scriptingosx.com/2019/07/moving-to-zsh-06-customizing-the-zsh-prompt/
#

# my default prompt:
#   rachel@Rachels-MacBook-Pro .zsh % echo $PROMPT
#   %n@%m %1~ %# 

# source the git-provided git prompt
# source: https://github.com/git/git/blob/master/contrib/completion/git-prompt.sh
source ~/.git-prompt.sh

# allow prompt substitution, show dirty state in color (incl. untracked files), define prompt
# source: same script as above
setopt prompt_subst
GIT_PS1_SHOWDIRTYSTATE=1
GIT_PS1_SHOWCOLORHINTS=1
GIT_PS1_SHOWUNTRACKEDFILES=1
precmd () { __git_ps1 "%B%F{magenta}%1/%f%b " "👑 " "| %s " }

export PATH="${KREW_ROOT:-$HOME/.krew}/bin:/opt/homebrew/opt/openjdk@17/bin:$PATH"

# bun completions
[ -s "/Users/rachel/.bun/_bun" ] && source "/Users/rachel/.bun/_bun"

# bun
export BUN_INSTALL="$HOME/.bun"
export PATH="$BUN_INSTALL/bin:$PATH"

# libpq: postgres CLI tools (psql, pg_dump) without the server; keg-only so needs explicit PATH
export PATH="/opt/homebrew/opt/libpq/bin:$PATH"
export CDPATH="$HOME/coding/qom-meta-worktrees:$CDPATH"

test -e "${HOME}/.iterm2_shell_integration.zsh" && source "${HOME}/.iterm2_shell_integration.zsh"

