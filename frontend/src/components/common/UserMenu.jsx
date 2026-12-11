import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronDown, ChevronRight, LogOut, UserRound } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import "../../styles/user-menu.css";

const UserMenu = () => {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef(null);
  const navigate = useNavigate();

  const { user, logout, loadUserProfile } = useAuth();

  // Display the actual profile loaded from the backend.
  // localStorage is only a temporary fallback while the
  // profile is loading; the backend remains the source of truth.
  const storedName = localStorage.getItem("full_name");
  const storedEmail = localStorage.getItem("email");

  const fullName =
    user?.full_name?.trim() ||
    storedName?.trim() ||
    "Candidate";

  const email =
    user?.email ||
    storedEmail ||
    "Email unavailable";

  const initial = fullName.charAt(0).toUpperCase() || "C";
  const firstName = fullName.split(/\s+/)[0] || "Candidate";

  // Refresh the profile when opening the menu if the
  // authenticated user has no name in the current state.
  useEffect(() => {
    if (
      user &&
      !user.full_name?.trim() &&
      typeof loadUserProfile === "function"
    ) {
      loadUserProfile().catch((error) => {
        console.error("Failed to refresh user profile:", error);
      });
    }
  }, [user, loadUserProfile]);

  // Close the dropdown when clicking outside it.
  useEffect(() => {
    const handleOutsideClick = (event) => {
      if (
        menuRef.current &&
        !menuRef.current.contains(event.target)
      ) {
        setIsOpen(false);
      }
    };

    const handleEscape = (event) => {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener(
        "mousedown",
        handleOutsideClick
      );

      document.removeEventListener(
        "keydown",
        handleEscape
      );
    };
  }, []);

  const handleProfile = () => {
    setIsOpen(false);
    navigate("/candidate/profile");
  };

  const handleLogout = () => {
    setIsOpen(false);
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="user-menu" ref={menuRef}>
      <button
        type="button"
        className={`user-menu__trigger ${
          isOpen ? "is-open" : ""
        }`}
        onClick={() => setIsOpen((current) => !current)}
        aria-label="Open account menu"
        aria-haspopup="menu"
        aria-expanded={isOpen}
      >
        <span className="user-menu__trigger-avatar" aria-hidden="true">
          {initial}
          <i className="user-menu__presence" />
        </span>

        <span className="user-menu__trigger-name">
          {firstName}
        </span>

        <ChevronDown
          size={16}
          className="user-menu__chevron"
          aria-hidden="true"
        />
      </button>

      {isOpen && (
        <div className="user-menu__dropdown" role="menu">
          <div className="user-menu__cover" aria-hidden="true" />

          <div className="user-menu__identity">
            <div className="user-menu__avatar">
              {initial}
            </div>

            <div className="user-menu__identity-text">
              <p className="user-menu__name">
                {fullName}
              </p>

              <p className="user-menu__email">
                {email}
              </p>

              <span className="user-menu__status">
                <i />
                Candidate
              </span>
            </div>
          </div>

          <div className="user-menu__divider" />

          <button
            type="button"
            className="user-menu__item"
            onClick={handleProfile}
            role="menuitem"
          >
            <span className="user-menu__item-icon" aria-hidden="true">
              <UserRound size={17} />
            </span>
            <span className="user-menu__item-text">
              <strong>Profile</strong>
              <small>View and manage your details</small>
            </span>
            <ChevronRight
              size={16}
              className="user-menu__item-arrow"
              aria-hidden="true"
            />
          </button>

          <button
            type="button"
            className="user-menu__item user-menu__item--logout"
            onClick={handleLogout}
            role="menuitem"
          >
            <span className="user-menu__item-icon" aria-hidden="true">
              <LogOut size={17} />
            </span>
            <span className="user-menu__item-text">
              <strong>Logout</strong>
              <small>Sign out of SkillFit AI</small>
            </span>
            <ChevronRight
              size={16}
              className="user-menu__item-arrow"
              aria-hidden="true"
            />
          </button>
        </div>
      )}
    </div>
  );
};

export default UserMenu;