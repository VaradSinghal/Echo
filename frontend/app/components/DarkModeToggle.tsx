import React, { useState, useEffect } from 'react';

export const DarkModeToggle = () => {
    const [isDark, setIsDark] = useState(false);
    
    useEffect(() => {
        if (isDark) {
            document.documentElement.classList.add('dark');
        } else {
            document.documentElement.classList.remove('dark');
        }
    }, [isDark]);
    
    const toggle = () => {
        setIsDark(!isDark);
    };
    
    return (
        <button 
            onClick={toggle} 
            className="p-2 rounded-full bg-gray-200 dark:bg-gray-800 text-gray-800 dark:text-gray-200 transition-colors"
            aria-label="Toggle Dark Mode"
        >
            {isDark ? 'Dark' : 'Light'}
        </button>
    );
};
