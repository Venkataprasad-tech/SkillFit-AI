import { useEffect, useState } from "react";
import {
  AlertCircle,
  Briefcase,
  CheckCircle2,
  Languages,
  Mail,
  MapPin,
  Pencil,
  Phone,
  User,
} from "lucide-react";
import {
  getMyProfile,
  updateMyProfile,
} from "../../services/candidateService";
import "../../styles/CandidateWorkspace.css";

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
    icon: User,
  },
  {
    name: "phone_number",
    label: "Phone number",
    placeholder: "Enter your phone number",
    type: "tel",
    maxLength: 30,
    icon: Phone,
  },
  {
    name: "district",
    label: "District",
    placeholder: "Enter your district",
    type: "text",
    maxLength: 100,
    icon: MapPin,
  },
  {
    name: "preferred_language",
    label: "Preferred language",
    placeholder: "e.g. English",
    type: "text",
    maxLength: 50,
    icon: Languages,
  },
  {
    name: "skill_category",
    label: "Skill category",
    placeholder: "e.g. Generative AI",
    type: "text",
    maxLength: 100,
    icon: Briefcase,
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
      <div className="cw-state" role="status">
        Loading your profile...
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="cw-heading">
        <div>
          <h2>Personal details</h2>
          <p>
            {isEditing
              ? "Update your details below and save your changes."
              : "Your details are currently read-only. Update your personal details, preferred language, location, and skill category."}
          </p>
        </div>

        {!isEditing && (
          <button
            type="button"
            className="cw-btn cw-btn--primary"
            onClick={handleEdit}
          >
            <Pencil size={16} />
            Edit Profile
          </button>
        )}
      </div>

      {error && (
        <div className="cw-message cw-message--error" role="alert">
          <AlertCircle size={17} />
          {error}
        </div>
      )}

      {success && (
        <div className="cw-message cw-message--success" role="status">
          <CheckCircle2 size={17} />
          {success}
        </div>
      )}

      <div className="cw-form__grid">
        {PROFILE_FIELDS.map((field) => {
          const Icon = field.icon;

          return (
            <div className="cw-field" key={field.name}>
              <label htmlFor={`profile-${field.name}`}>
                {field.label.toUpperCase()}
                {field.required && (
                  <span className="cw-field__req"> *</span>
                )}
              </label>

              <div className="cw-field__box">
                <Icon size={17} />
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
                  className="cw-input"
                />
              </div>
            </div>
          );
        })}

        <div className="cw-field">
          <label htmlFor="profile-email">EMAIL ADDRESS</label>

          <div className="cw-field__box">
            <Mail size={17} />
            <input
              id="profile-email"
              name="email"
              type="email"
              value={form.email}
              readOnly
              className="cw-input"
            />
          </div>

          <p className="cw-field__hint">
            Email changes require a separate verification process.
          </p>
        </div>
      </div>

      {isEditing && (
        <div className="cw-form__actions">
          <button
            type="button"
            className="cw-btn cw-btn--ghost"
            onClick={handleCancel}
            disabled={isSaving}
          >
            Cancel
          </button>

          <button
            type="submit"
            className="cw-btn cw-btn--primary"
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