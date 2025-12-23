import React, { useEffect } from "react";
import useAuthStore from "@/lib/authStore";
import SignIn from "@/components/SignIn";
import AppHeader from "./components/AppHeader";

type Props = {
  children: React.ReactNode;
};

const AuthLayout: React.FC<Props> = ({ children }) => {
  const user = useAuthStore((s) => s.user);
  const restore = useAuthStore((s) => s.restoreFromStorage);

  useEffect(() => {
    restore();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

    return (
      <div className="min-h-screen w-full flex flex-col">
        <div className="relative z-10">
        <AppHeader user={user} onSignOut={()=>{
          useAuthStore.getState().signOut();
        }}/>
        </div>
        {user ?
          children
          :
          <SignIn classname="m-auto"/>
        }
      </div>
    );
};

export default AuthLayout;
