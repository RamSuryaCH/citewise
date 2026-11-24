# Git branching basics

A Git branch is a movable pointer to a commit. Creating a branch is cheap because Git only writes a small reference file; it does not copy the project.

## HEAD

`HEAD` normally points at the branch you have checked out. When you commit, the branch that HEAD points to moves forward to the new commit. If you check out a commit directly instead of a branch, you are in "detached HEAD" state, and new commits are not on any branch unless you create one.

## Merging

`git merge feature` brings the work of `feature` into the current branch. If the current branch has not moved since `feature` was created, Git performs a fast-forward: it just moves the pointer and creates no merge commit. Otherwise Git creates a merge commit with two parents. A merge conflict happens when both sides changed the same lines; Git stops and asks you to edit the files, `git add` them, and finish the merge.

## Rebasing

`git rebase main` replays your branch's commits on top of the latest `main`, producing a linear history. Rebasing rewrites commit IDs, so you should not rebase commits that other people have already pulled. Force-pushing a rebased branch overwrites the remote history, which is why teams protect shared branches.
