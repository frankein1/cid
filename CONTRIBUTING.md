# Contribuer à ce projet / Contributing to this Project

## 🇫🇷 Français

Merci de votre intérêt pour cet outil destiné aux travailleurs sociaux !
Ce projet est conçu pour être libre, ouvert et évolutif grâce à la communauté.

### Comment contribuer ?

Nous accueillons toutes les propositions d'améliorations, de corrections de bugs ou de nouvelles fonctionnalités. La branche de travail est **`render`** : partez d'elle, et proposez vos modifications vers elle.

1. **Forkez le projet** : bouton « Fork » en haut à droite du dépôt, pour créer une copie sur votre compte GitHub.
2. **Clonez votre fork et créez une branche** dédiée à votre tâche :

   ```bash
   git clone https://github.com/VOTRE_UTILISATEUR/cid.git
   cd cid
   git checkout -b feature/nouvelle-fonctionnalite
   ```

3. **Installez CID et lancez les tests** : voir `docs/INSTALLATION.md`.
4. **Enregistrez vos changements** avec des messages clairs :

   ```bash
   git add .
   git commit -m "Ajout de la fonction X"
   ```

5. **Mettez votre branche à jour** si le projet a évolué depuis votre fork, pour éviter les conflits de fusion :

   ```bash
   # une seule fois : ajouter le dépôt original comme « upstream »
   git remote add upstream https://github.com/frankein1/cid.git

   git fetch upstream
   git merge upstream/render
   ```

6. **Poussez vers votre fork** :

   ```bash
   git push origin feature/nouvelle-fonctionnalite
   ```

7. **Ouvrez une pull request** vers la branche `render` du dépôt original (bouton « Compare & pull request ») :
   - **Titre** : descriptif (ex. « Ajout du module de gestion des dossiers »).
   - **Description** : ce que vous avez fait, pourquoi c'est utile pour les travailleurs sociaux, et comment tester.
   - **Lien vers une issue** : si vous répondez à une demande existante, mentionnez-la (ex. « Closes #12 »).

Les tests se lancent automatiquement sur la pull request. Le mainteneur reçoit une notification pour examiner et éventuellement fusionner votre code.

### Pourquoi ouvrir une pull request ?

Notre objectif est de créer un outil communautaire riche. En ouvrant une pull request plutôt que de laisser votre code dans un fork isolé :

- vous permettez à la communauté de bénéficier de vos ajouts immédiatement ;
- vous aidez à améliorer le projet principal pour tous les acteurs du social ;
- vous facilitez l'intégration de fonctionnalités que je n'avais pas envisagées initialement.

**Note importante** : bien que la licence AGPLv3 garantisse que vos modifications restent open source, nous vous encourageons vivement à proposer vos améliorations par une pull request, pour qu'elles soient intégrées directement au projet principal. Cela évite la fragmentation de l'outil et assure que tout le monde bénéficie des mêmes évolutions.

### Directives de code

- Respectez le style de code existant (indentation, noms de variables, etc.).
- Si vous ajoutez une fonctionnalité complexe, ajoutez des commentaires explicatifs.
- **Mettez à jour la documentation** (`README.md`, `docs/`) dans la même pull request que le code qu'elle décrit.
- Aucune donnée réelle dans le dépôt : ni usager, ni agent, ni document interne d'une collectivité (`docs/DONNEES_FICTIVES.md`).
- Assurez-vous que le code fonctionne sur les environnements cibles (navigateurs modernes, systèmes d'exploitation courants utilisés par les travailleurs sociaux).
- Testez vos modifications localement avant de pousser.

### Questions ?

Pour toute question, problème technique ou besoin spécifique, ouvrez une « issue » pour en discuter. Pour une faille de sécurité, suivez `SECURITY.md` : pas de ticket public.

Merci de faire partie de cette initiative pour le bien commun !

---

## 🇬🇧 English

Thank you for your interest in this tool designed for social workers!
This project is built to be free, open, and evolving thanks to the community.

### How to contribute

We welcome all proposals for improvements, bug fixes, or new features. The working branch is **`render`**: start from it, and target it with your pull request.

1. **Fork the project**: click the "Fork" button in the top right corner of the repository to create a copy on your GitHub account.
2. **Clone your fork and create a branch** dedicated to your task:

   ```bash
   git clone https://github.com/YOUR_USERNAME/cid.git
   cd cid
   git checkout -b feature/new-feature
   ```

3. **Install CID and run the tests**: see `docs/INSTALLATION.md` (in French).
4. **Commit your changes** with clear messages:

   ```bash
   git add .
   git commit -m "Add feature X"
   ```

5. **Update your branch** if the project has evolved since you forked it, to avoid merge conflicts:

   ```bash
   # once only: add the original repository as "upstream"
   git remote add upstream https://github.com/frankein1/cid.git

   git fetch upstream
   git merge upstream/render
   ```

6. **Push to your fork**:

   ```bash
   git push origin feature/new-feature
   ```

7. **Open a pull request** against the `render` branch of the original repository ("Compare & pull request" button):
   - **Title**: be descriptive (e.g., "Add file management module").
   - **Description**: explain what you did, why it is useful for social workers, and how to test it.
   - **Link to an issue**: if you are addressing an existing request, mention it (e.g., "Closes #12").

Tests run automatically on the pull request. The maintainer will receive a notification to review and potentially merge your code.

### Why open a pull request?

Our goal is to create a rich community tool. By opening a pull request instead of leaving your code in an isolated fork:

- you allow the community to benefit from your additions immediately;
- you help improve the main project for all social sector actors;
- you facilitate the integration of features I hadn't initially envisioned.

**Important note**: while the AGPLv3 license ensures that your modifications remain open source, we strongly encourage you to propose your improvements via a pull request so they can be integrated directly into the main project. This avoids fragmenting the tool and ensures everyone benefits from the same evolutions.

### Code guidelines

- Respect the existing code style (indentation, variable names, etc.).
- If you add a complex feature, add explanatory comments.
- **Update the documentation** (`README.md`, `docs/`) in the same pull request as the code it describes.
- No real data in the repository: no service users, no staff, no internal documents.
- Ensure the code works on target environments (modern browsers, common operating systems used by social workers).
- Test your modifications locally before pushing.

### Questions?

If you have questions, technical issues, or specific project needs, please open an "issue" to discuss. For a security flaw, follow `SECURITY.md`: no public ticket.

Thank you for being part of this initiative for the common good!
