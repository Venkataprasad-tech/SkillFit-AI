
import { useEffect, useState } from "react";
import {
  getMyProfile,
  updateMyProfile,
} from "../../services/candidateService";
import "../../styles/candidate-profile.css";

const EMPTY_PROFILE = {
  full_name: "",
  phone_number: "",
  district: "",
  preferred_language: "",
  skill_category: "",
  email: "",
};

const PROFILE_FIELDS = [
  {
    name: "full_name",
    label: "Full name",
    placeholder: "Enter your full name",
    type: "text",
    required: true,
    maxLength: 150,
  },
  {
    name: "phone_number",
    label: "Phone number",
    placeholder: "Enter your phone number",
    type: "tel",
    maxLength: 30,
  },
  {
    name: "district",
    label: "District",
    placeholder: "Enter your district",
    type: "text",
    maxLength: 100,
  },
  {
    name: "preferred_language",
    label: "Preferred language",
    placeholder: "e.g. English",
    type: "text",
    maxLength: 50,
  },
  {
    name: "skill_category",
    label: "Skill category",
    placeholder: "e.g. Generative AI",
    type: "text",
    maxLength: 100,
  },
];

const toFormValues = (profile) => ({
  full_name: profile?.full_name || "",
  phone_number: profile?.phone_number || "",
  district: profile?.district || "",
  preferred_language: profile?.preferred_language || "",
  skill_category: profile?.skill_category || "",
  email: profile?.email || "",
});

const ProfileEditor = ({ onSaved }) => {
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [form, setForm] = useState(EMPTY_PROFILE);
  const [isEditing, setIsEditing] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    let isMounted = true;

    const loadProfile = async () => {
      try {
        setIsLoading(true);
        setError("");

        const data = await getMyProfile();

        if (!isMounted) return;

        const values = toFormValues(data);
        setProfile(values);
        setForm(values);
      } catch (err) {
        if (!isMounted) return;

        setError(
          err?.response?.data?.detail ||
            "Unable to load your profile. Please try again."
        );
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    loadProfile();

    return () => {
      isMounted = false;
    };
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));

    setError("");
    setSuccess("");
  };

  const handleEdit = () => {
    setForm({ ...profile });
    setError("");
    setSuccess("");
    setIsEditing(true);
  };

  const handleCancel = () => {
    setForm({ ...profile });
    setError("");
    setSuccess("");
    setIsEditing(false);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!isEditing || isSaving) return;

    const fullName = form.full_name.trim();

    if (fullName.length < 2) {
      setError("Full name must contain at least 2 characters.");
      return;
    }

    const payload = {
      full_name: fullName,
      phone_number: form.phone_number.trim(),
      district: form.district.trim(),
      preferred_language: form.preferred_language.trim(),
      skill_category: form.skill_category.trim(),
    };

    try {
      setIsSaving(true);
      setError("");
      setSuccess("");

      const savedProfile = await updateMyProfile(payload);
      const updatedValues = toFormValues(savedProfile);

      setProfile(updatedValues);
      setForm(updatedValues);
      setIsEditing(false);
      setSuccess("Your profile has been updated successfully.");

      // Refresh the parent/AuthContext if a callback was supplied.
      if (typeof onSaved === "function") {
        await onSaved(savedProfile);
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Unable to save your profile. Please try again."
      );
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="profile-editor__state" role="status">
        Loading your profile...
      </div>
    );
  }

  return (
    <form
      className="profile-editor"
      onSubmit={handleSubmit}
      noValidate
    >
      <div className="profile-editor__header">
        <div>
          <h3 className="profile-editor__title">
            Personal details
          </h3>

          <p className="profile-editor__description">
            {isEditing
              ? "Update your details below and save your changes."
              : "Your details are currently read-only."}
          </p>
        </div>

        {!isEditing && (
          <button
            type="button"
            className="profile-editor__button profile-editor__button--primary"
            onClick={handleEdit}
          >
            Edit Profile
          </button>
        )}
      </div>

      {error && (
        <div
          className="profile-editor__message profile-editor__message--error"
          role="alert"
        >
          {error}
        </div>
      )}

      {success && (
        <div
          className="profile-editor__message profile-editor__message--success"
          role="status"
        >
          {success}
        </div>
      )}

      <div className="profile-editor__grid">
        {PROFILE_FIELDS.map((field) => (
          <div
            className="profile-editor__field"
            key={field.name}
          >
            <label htmlFor={`profile-${field.name}`}>
              {field.label}
              {field.required && (
                <span className="profile-editor__required">
                  {" "}*
                </span>
              )}
            </label>

            <input
              id={`profile-${field.name}`}
              name={field.name}
              type={field.type}
              value={form[field.name]}
              placeholder={field.placeholder}
              onChange={handleChange}
              readOnly={!isEditing}
              required={field.required}
              maxLength={field.maxLength}
              autoComplete={
                field.name === "full_name"
                  ? "name"
                  : field.name === "phone_number"
                    ? "tel"
                    : "off"
              }
              className={
                isEditing
                  ? "profile-editor__input"
                  : "profile-editor__input profile-editor__input--readonly"
              }
            />
          </div>
        ))}

        <div className="profile-editor__field">
          <label htmlFor="profile-email">
            Email address
          </label>

          <input
            id="profile-email"
            name="email"
            type="email"
            value={form.email}
            readOnly
            className="profile-editor__input profile-editor__input--readonly"
          />

          <p className="profile-editor__hint">
            Email changes require a separate verification process.
          </p>
        </div>
      </div>

      {isEditing && (
        <div className="profile-editor__actions">
          <button
            type="button"
            className="profile-editor__button profile-editor__button--secondary"
            onClick={handleCancel}
            disabled={isSaving}
          >
            Cancel
          </button>

          <button
            type="submit"
            className="profile-editor__button profile-editor__button--primary"
            disabled={isSaving}
          >
            {isSaving ? "Saving..." : "Save Changes"}
          </button>
        </div>
      )}
    </form>
  );
};

export default ProfileEditor;
