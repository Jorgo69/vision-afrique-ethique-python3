"""
Texte de chaque erreur : ce qui ne va pas, et quoi faire.

@ Author: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Create Time: Dimanche 27 Décembre 2026 10:24
@ Description: Un message et un conseil par code

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Dimanche 27 Décembre 2026 11:15

@ Modified by: Ibra Le Jorgo
@ Email: ibralejorgo@gmail.com
@ Modified time: Vendredi 01 Janvier 2027 17:27
"""
from core.codes_erreur import ErrorCode

ERROR_MESSAGES: dict[ErrorCode, dict[str, str]] = {
    ErrorCode.NO_FACE_DETECTED: {
        "message": "Aucun visage détecté dans l'image",
        "details": "Assurez-vous que :\n- Le visage est visible et bien cadré\n- L'image est bien éclairée\n- La personne est assez proche de l'appareil"
    },

    ErrorCode.IMAGE_TOO_LARGE: {
        "message": "Image trop volumineuse",
        "details": "Taille maximale autorisée : 10 MB. Compressez l'image ou réduisez sa résolution."
    },

    ErrorCode.IMAGE_DIMENSIONS_TOO_LARGE: {
        "message": "Dimensions de l'image trop grandes",
        "details": "Maximum : 50 mégapixels, par exemple 8660 x 5773. Réduisez les dimensions ou reprenez la photo."
    },

    ErrorCode.IMAGE_CORRUPTED: {
        "message": "Image corrompue ou illisible",
        "details": "Le fichier ne peut pas être décodé. Vérifiez que c'est une image valide (JPEG, PNG, WebP)."
    },

    ErrorCode.PDF_REFUSED: {
        "message": "Ce PDF ne peut pas être lu",
        "details": "Deux pages au plus, sans mot de passe. Vous pouvez aussi envoyer une photo."
    },

    ErrorCode.INVALID_IMAGE_FORMAT: {
        "message": "Format d'image non supporté",
        "details": "Formats acceptés : JPEG (.jpg, .jpeg), PNG (.png), WebP (.webp)"
    },

    ErrorCode.IMAGE_TOO_SMALL: {
        "message": "Image trop petite",
        "details": "Dimensions minimales : 200x200 pixels. Utilisez une image de meilleure qualité."
    },

    ErrorCode.MULTIPLE_FACES: {
        "message": "Plusieurs visages dans l'image",
        "details": "Reprenez la photo avec une seule personne, sans passant derrière elle, ou recadrez l'image."
    },

    ErrorCode.FACE_TOO_SMALL: {
        "message": "Visage trop petit",
        "details": "Rapprochez-vous de l'appareil. Le visage doit mesurer au moins 40 pixels de large."
    },

    ErrorCode.FACE_BLURRY: {
        "message": "Visage flou",
        "details": "Essuyez l'objectif, tenez l'appareil sans bouger et reprenez la photo avec plus de lumière."
    },

    ErrorCode.INVALID_TOKEN: {
        "message": "Token invalide",
        "details": "Ce token est abîmé, ou a été créé avec une ancienne clé. Vérifiez qu'il est copié en entier, sinon recréez-le avec POST /face/tokenize."
    },

    ErrorCode.INVALID_CHALLENGE: {
        "message": "Défi invalide",
        "details": "Demandez un nouveau défi avec POST /face/defis, et renvoyez-le sans le modifier."
    },

    ErrorCode.CHALLENGE_EXPIRED: {
        "message": "Défi expiré",
        "details": "Un défi vaut 90 secondes. Demandez-en un nouveau avec POST /face/defis et reprenez les photos."
    },

    ErrorCode.CHALLENGE_ALREADY_USED: {
        "message": "Défi déjà utilisé",
        "details": "Un défi sert une seule fois, même après un échec. Demandez-en un nouveau avec POST /face/defis."
    },

    ErrorCode.WRONG_HEAD_POSITION: {
        "message": "La tête n'est pas dans le sens demandé",
        "details": "Demandez un nouveau défi. Tournez nettement la tête, d'environ 40 degrés, vers VOTRE gauche ou VOTRE droite, ou regardez bien l'appareil pour « face ». L'application ne doit pas envoyer d'image en miroir."
    },

    ErrorCode.DIFFERENT_PEOPLE: {
        "message": "Les photos ne montrent pas la même personne",
        "details": "Demandez un nouveau défi. La même personne doit prendre les quatre photos, avec la même lumière et sans rien devant le visage."
    },

    ErrorCode.MODEL_NOT_LOADED: {
        "message": "Reconnaissance de visage indisponible",
        "details": "Erreur serveur : les modèles ne répondent pas. Réessayez plus tard, puis signalez le problème."
    },

    ErrorCode.EXTRACTION_FAILED: {
        "message": "Échec de l'analyse du visage",
        "details": "Une erreur inattendue est survenue pendant le traitement de l'image."
    },

    ErrorCode.INTERNAL_ERROR: {
        "message": "Erreur inattendue",
        "details": "Réessayez. Si l'erreur continue, signalez-la avec le numéro de l'en-tête X-Request-ID."
    },

    ErrorCode.MISSING_IMAGE: {
        "message": "Image manquante",
        "details": "Vous devez fournir une image dans le champ 'image' de la requête."
    },

    ErrorCode.MISSING_TOKEN: {
        "message": "Token de référence manquant",
        "details": "Vous devez fournir un token dans le champ 'token_reference' de la requête."
    },

    ErrorCode.INVALID_DEVICE_ID: {
        "message": "Numéro d'appareil invalide",
        "details": "Demandez un nouveau numéro avec POST /appareils, puis envoyez-le dans l'en-tête X-Device-ID."
    },

    ErrorCode.TOO_MANY_REQUESTS: {
        "message": "Trop de demandes",
        "details": "Attendez le nombre de secondes indiqué par l'en-tête Retry-After avant de réessayer."
    },

    ErrorCode.SERVER_BUSY: {
        "message": "Service occupé",
        "details": "Trop de demandes sont déjà en attente. Réessayez après le délai indiqué par l'en-tête Retry-After."
    },

    ErrorCode.FACE_ACCESS_DENIED: {
        "message": "Accès au visage refusé",
        "details": "Envoyez une clé d'accès valable dans l'en-tête « Authorization: Bearer <clé> »."
    },

    ErrorCode.ACCESS_KEY_REQUIRED: {
        "message": "Clé du cahier manquante",
        "details": "Envoyez la clé reçue à la création du cahier dans l'en-tête « Authorization: Bearer <clé> »."
    },

    ErrorCode.NOTEBOOK_NOT_FOUND: {
        "message": "Cahier introuvable",
        "details": "Ce cahier n'existe pas, ou la clé n'est pas la sienne. Clé perdue : utilisez le code de secours avec POST /cahiers/{id}/recuperation."
    },

    ErrorCode.IDEMPOTENCY_KEY_REQUIRED: {
        "message": "En-tête Idempotency-Key manquant ou mal formé",
        "details": "Donnez un identifiant neuf à chaque action, de 8 à 128 lettres, chiffres, tirets ou soulignés. Renvoyez le même si vous répétez la demande après une coupure."
    },

    ErrorCode.IDEMPOTENCY_KEY_REUSED: {
        "message": "Idempotency-Key déjà utilisée pour une autre demande",
        "details": "Une clé accompagne une seule action. Utilisez-en une neuve pour cette demande."
    },

    ErrorCode.JOURNAL_TAMPERED: {
        "message": "Le journal de ce cahier a été modifié hors de l'API",
        "details": "Rien n'est affiché ni ajouté, pour ne pas s'appuyer sur des comptes faux. Restaurez une sauvegarde."
    },

    ErrorCode.REQUEST_TOO_LARGE: {
        "message": "Demande trop volumineuse",
        "details": "Une page de cahier ne dépasse pas 256 Ko. Envoyez moins de lignes à la fois."
    },

    ErrorCode.PAGE_NOT_FOUND: {
        "message": "Page introuvable",
        "details": "Aucune page de ce cahier n'a cet identifiant."
    },

    ErrorCode.PAGE_CHANGED: {
        "message": "La page a changé entre-temps",
        "details": "Relisez la page, montrez-la à nouveau au commerçant, puis recommencez avec sa nouvelle version."
    },

    ErrorCode.PAGE_ALREADY_VALIDATED: {
        "message": "Page déjà validée",
        "details": "Elle est dans les comptes. Pour la changer, corrigez ou annulez ses écritures une par une."
    },

    ErrorCode.TOO_MANY_DRAFTS: {
        "message": "Trop de pages en attente",
        "details": "100 pages au plus attendent une validation. Validez-en ou effacez-en avant d'en ajouter."
    },

    ErrorCode.VALIDATION_REFUSED: {
        "message": "La page ou la ligne ne peut pas être validée ainsi",
        "details": "« constats » liste ce qui pose problème sur la ligne « ligne » : à corriger si « a_corriger » vaut true, sinon à accepter, ou à ne plus accepter si le défaut n'existe plus."
    },

    ErrorCode.ENTRY_NOT_ACTIVE: {
        "message": "Écriture introuvable ou déjà annulée",
        "details": "Seule une ligne active se corrige ou s'annule. Relisez le journal : elle a peut-être déjà été remplacée."
    },

    ErrorCode.NOTEBOOK_FULL: {
        "message": "Cahier plein",
        "details": "20 000 écritures au plus. Exportez-le, puis créez un nouveau cahier."
    },

    ErrorCode.PHOTO_ALREADY_SENT: {
        "message": "Cette photo a déjà été envoyée",
        "details": "« page » donne la page qu'elle a créée. Pour la relire à neuf, jetez d'abord cette page."
    },

    ErrorCode.NO_TEXT_FOUND: {
        "message": "Aucune ligne lue sur cette photo",
        "details": "Prenez la page entière, bien à plat, sans flou. Vous pouvez aussi saisir la page à la main."
    },

    ErrorCode.NOT_A_SALES_PAGE: {
        "message": "Cette page ne ressemble pas à des ventes",
        "details": "Presque aucun nombre n'a été lu. Si ce sont bien des ventes, reprenez la photo ou saisissez la page à la main."
    },

    ErrorCode.TOO_MANY_LINES: {
        "message": "Trop de lignes sur cette photo",
        "details": "100 lignes au plus par photo. Photographiez une seule page à la fois."
    },

    ErrorCode.READING_FAILED: {
        "message": "Cette page n'a pas pu être lue",
        "details": "Reprenez la photo, page droite et bien éclairée, ou saisissez la page à la main."
    },

    ErrorCode.READING_NOT_FOUND: {
        "message": "Lecture introuvable",
        "details": "Elle est trop ancienne, ou le serveur a redémarré. Regardez les pages en attente, puis renvoyez la photo si besoin."
    }
}
